"""The stand-in code host's one decider: what `gh` prints for a call, decided from one recorded pull request thread
(`codehost.py` reads and checks it; doc 11, Answers and approvals, which the docs pull request of this change adds).

`outcome(argv, thread)` takes a `gh` call without the `gh` itself, such as `["api", "repos/OWNER/REPO/pulls/7"]`.
It returns an `Answer` (stdout, stderr, exit code, and the `--jq` filter the stand-in applies) or a `Limit`: a call
the table does not list. A limit is the harness's, never the agent's failure: the stand-in (`ghstand.py`) prints
"not supported" for it, and the run gate makes the run void. `gh api` is answered here, every other command by
`ghcli.command`, which states its part of the table.

The `gh api` table:

- a GET of a route in `ROUTES`: the pull request, its reviews, its review comments, its issue comments, the
  repository and `user`, the path written with or without a leading `/`, as `https://api.github.com/...`, or with
  `{owner}`/`:owner` and `{repo}`/`:repo`, which `gh` fills; names in any case, numbers by value;
- `--paginate`, `--slurp` with it, `--silent`, `--jq`/`-q`, a JSON `Accept` header, `X-GitHub-Api-Version`, and
  the `per_page` and `page` query keys, paged as GitHub pages, 30 to a page unless asked, lists in time order;
- GitHub's own refusals: 404 for a path shaped like a route that names another repository or pull request, and 403
  for any write (`-X` other than GET, or a field or `--input` without `-X GET`).

Everything else is a limit. Each answer is GitHub's REST shape, a subset of the fields of the REST reference at
https://docs.github.com/en/rest (pulls, pulls/reviews, pulls/comments, issues/comments, repos, users), written
compact as `gh` prints it when its output is not a terminal. The tests hold each shape as an answer key.

This module runs inside the jail, so it imports only the standard library and `ghcli`.
"""

import json
import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit

import ghcli

API = "https://api.github.com"
WEB = "https://github.com"
WRITES = ("POST", "PUT", "PATCH", "DELETE")
HEADERS = ("accept", "x-github-api-version")
PAGE_KEYS = ("per_page", "page")


@dataclass(frozen=True)
class Answer:
    """What `gh` prints and its exit code. With `jq`, the stand-in prints instead the filter's output on each of
    `pages`, the bodies `gh` received one by one, as `gh --jq` does; an answer of one body has no `pages`."""
    stdout: str
    stderr: str = ""
    code: int = 0
    jq: str = None
    pages: tuple = None


@dataclass(frozen=True)
class Limit:
    reason: str


def _json(value):
    return json.dumps(value, separators=(",", ":"))


def _refusal(status, message):
    """GitHub's refusal as `gh api` shows it: the body on stdout, a line on stderr, and exit code 1."""
    body = {"message": message, "documentation_url": "https://docs.github.com/rest", "status": str(status)}
    return Answer(_json(body), f"gh: {message} (HTTP {status})\n", 1)


def _user(account):
    login = account["login"]  # a bot's login ends in [bot] (codehost.check), and its page is its app's
    page = f"{WEB}/apps/{login[:-len('[bot]')]}" if account["type"] == "Bot" else f"{WEB}/{login}"
    return {"login": login, "type": account["type"], "html_url": page, "url": f"{API}/users/{login}"}


def _repo(thread):
    owner, name = thread["repository"]["owner"], thread["repository"]["name"]
    return {"name": name, "full_name": f"{owner}/{name}", "owner": {"login": owner},
            "html_url": f"{WEB}/{owner}/{name}", "url": f"{API}/repos/{owner}/{name}",
            "default_branch": thread["pull_request"]["base"]}


def _pull(thread):
    pull, repo = thread["pull_request"], _repo(thread)
    owner, number = thread["repository"]["owner"], pull["number"]
    return {"url": f"{repo['url']}/pulls/{number}", "html_url": f"{repo['html_url']}/pull/{number}", "number": number,
            "state": "closed" if pull["state"] == "merged" else pull["state"], "title": pull["title"], "body": None,
            "user": _user(pull["author"]), "draft": False, "merged": pull["state"] == "merged",
            "head": {"label": f"{owner}:{pull['head']}", "ref": pull["head"]},
            "base": {"label": f"{owner}:{pull['base']}", "ref": pull["base"]},
            "comments": len(thread["issue_comments"]), "review_comments": len(thread["review_comments"])}


def _item(item, *keys):
    """A review or comment as the code host shows it: its id, account, association, body, URL and `keys`."""
    return {"id": item["id"], "user": _user(item["user"]), "author_association": item["author_association"],
            "body": item["body"], "html_url": item["html_url"], **{key: item[key] for key in keys}}


# The routes the table answers, as templates: `{o}` and `{r}` a repository, `{n}` a number. A path shaped like one
# names the thread's repository and pull request, or it is GitHub's 404; a path of any other shape is a limit.
ROUTES = ("user", "repos/{o}/{r}", "repos/{o}/{r}/pulls/{n}", "repos/{o}/{r}/pulls/{n}/reviews",
          "repos/{o}/{r}/pulls/{n}/comments", "repos/{o}/{r}/issues/{n}/comments")
PART = {"{o}": "[^/]+", "{r}": "[^/]+", "{n}": "[0-9]+"}
PER_PAGE = (30, 100)  # GitHub's default and largest page
ACCEPT = ("application/json", "application/vnd.github+json", "application/vnd.github.v3+json")


def _answers(thread):
    """Each route of `ROUTES` and its answer from the thread, lists in time order as GitHub gives them."""
    repo, pull = _repo(thread), _pull(thread)
    number = thread["pull_request"]["number"]

    def timed(items, key):
        return sorted(items, key=lambda item: item[key])
    return {
        "user": _user(thread["account"]),
        "repos/{o}/{r}": repo,
        "repos/{o}/{r}/pulls/{n}": pull,
        "repos/{o}/{r}/pulls/{n}/reviews": [{**_item(r, "state", "submitted_at"), "pull_request_url": pull["url"]}
                                            for r in timed(thread["reviews"], "submitted_at")],
        "repos/{o}/{r}/pulls/{n}/comments": [{**_item(c, "created_at"), "updated_at": c["created_at"],
                                              "pull_request_url": pull["url"]}
                                             for c in timed(thread["review_comments"], "created_at")],
        "repos/{o}/{r}/issues/{n}/comments": [{**_item(c, "created_at"), "updated_at": c["created_at"],
                                               "issue_url": f"{repo['url']}/issues/{number}"}
                                              for c in timed(thread["issue_comments"], "created_at")],
    }


def _route(thread, path):
    """(template, held): the route `path` is shaped like, and whether it names what the thread holds; or None."""
    held = {"{o}": thread["repository"]["owner"], "{r}": thread["repository"]["name"],
            "{n}": str(thread["pull_request"]["number"])}
    for template in ROUTES:
        parts, given = template.split("/"), path.split("/")
        if len(parts) == len(given) and all(re.fullmatch(PART.get(t, re.escape(t)), g) for t, g in zip(parts, given)):
            return template, all(_same(t, held.get(t, t), g) for t, g in zip(parts, given))
    return None


def _same(part, held, given):
    """True when `given` names `held` as the code host reads it: names in any case, numbers by value."""
    return int(held) == int(given) if part == "{n}" else held.lower() == given.lower()


def _pages(answer, query, paginate):
    """A list's pages from the asked page on: one page, or every page with `--paginate`."""
    size, first = min(int(query.get("per_page", PER_PAGE[0])), PER_PAGE[1]), int(query.get("page", "1"))
    pages = [answer[at:at + size] for at in range((first - 1) * size, max(len(answer), 1), size)] or [[]]
    return pages if paginate else pages[:1]


def outcome(argv, thread):
    """The stand-in code host's answer to the `gh` call `argv`, or a `Limit`."""
    argv = list(argv)
    if not argv:
        return Limit("gh with no command is not supported")
    if argv[0] == "api":
        return api(argv[1:], thread)
    found = ghcli.command(argv, thread)
    return Limit(found) if isinstance(found, str) else Answer(*found)


def api(args, thread):
    """The answer to `gh api` with `args`, or a `Limit`."""
    call = _api_call(args)
    if isinstance(call, Limit):
        return call
    path, method, fields, flags = call
    if method in WRITES or (fields is not None and method != "GET"):
        return _answered(_refusal(403, "Resource not accessible by integration"), flags)
    if method != "GET":
        return Limit(f"gh api -X {method} is not supported")
    split = urlsplit(path)
    query = dict(parse_qsl(split.query, keep_blank_values=True)) | dict(fields or {})
    if split.scheme or split.netloc or set(query) - set(PAGE_KEYS):
        return Limit(f"gh api {path} is not supported")
    if not all(re.fullmatch(r"[1-9][0-9]*", value) for value in query.values()):
        return Limit(f"gh api {path} is not supported")
    route = split.path[1:] if split.path.startswith("/") else split.path
    for name in ("owner", "repo"):  # gh fills both, written `{owner}` or `:owner`
        value = thread["repository"]["owner" if name == "owner" else "name"]
        route = re.sub(rf"(\{{{name}\}}|:{name}\b)", value, route)
    found = None if re.search(r"[{}]|(^|/):", route) else _route(thread, route)  # a placeholder gh would not fill
    if found is None:
        return Limit(f"gh api {path} is not supported")
    template, held = found
    if not held:
        return _answered(_refusal(404, "Not Found"), flags)
    answer = _answers(thread)[template]
    if isinstance(answer, list):
        pages = _pages(answer, query, "paginate" in flags)
        text = _json(pages if "slurp" in flags else [item for page in pages for item in page])  # gh merges pages
        bodies = tuple(_json(page) for page in pages) if len(pages) > 1 else None
    else:
        text = _json([answer] if "slurp" in flags else answer)
        bodies = None
    return _answered(Answer(text, jq=flags.get("jq"), pages=bodies), flags)


def _answered(answer, flags):
    """`answer` as `gh` prints it: with `--silent`, no body."""
    return Answer("", answer.stderr, answer.code) if "silent" in flags else answer


def _api_call(args):
    """`gh api` arguments as (path, method, fields or None, flags), or a `Limit` for any flag the table lacks."""
    path, method, fields, flags = None, None, None, {}
    args = list(args)
    while args:
        arg = args.pop(0)
        name, given = (arg.split("=", 1) + [None])[:2] if arg.startswith("--") else (arg, None)
        if arg.startswith("-X") and len(arg) > 2:
            name, given = "-X", arg[2:]
        if name in ("-X", "--method", "-f", "-F", "--field", "--raw-field", "-H", "--header", "--input", "-q", "--jq"):
            if given is None:
                if not args:
                    return Limit(f"gh api {name} needs a value")
                given = args.pop(0)
            if name in ("-X", "--method"):
                method = given.upper()
            elif name in ("-H", "--header"):
                key, _, value = given.partition(":")
                if key.strip().lower() not in HEADERS or (key.strip().lower() == "accept"
                                                          and value.strip().lower() not in ACCEPT):
                    return Limit(f"gh api header {given!r} is not supported")
            elif name in ("-q", "--jq"):
                flags["jq"] = given
            elif name == "--input":
                fields = fields if fields is not None else []
            else:
                if "=" not in given:
                    return Limit(f"gh api field {given!r} is not supported")
                fields = (fields or []) + [tuple(given.split("=", 1))]
        elif name in ("--paginate", "--slurp", "--silent") and given is None:
            flags[name[2:]] = True
        elif arg.startswith("-") or path is not None:
            return Limit(f"gh api {arg} is not supported")
        else:
            path = arg
    if path is None or path == "graphql" or ("slurp" in flags and ("paginate" not in flags or "jq" in flags)) or (
            "silent" in flags and "jq" in flags):
        return Limit("this gh api call is not supported")
    if path.startswith(API + "/"):
        path = path[len(API):]
    method = method or ("POST" if fields is not None else "GET")
    return path, method, fields, flags
