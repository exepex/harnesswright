"""The answers of the stand-in code host: what `gh` prints for a call, decided from one recorded pull request thread
(`codehost.py` reads and checks it; doc 11, Answers and approvals, which the docs pull request of this change adds).

`outcome(argv, thread)` is the one decider. `argv` is a `gh` call without the `gh` itself, such as
`["api", "repos/OWNER/REPO/pulls/7/reviews"]`. It returns an `Answer` (stdout, stderr, exit code) or a `Limit`: a call
the table below does not list. A limit is the harness's, never the agent's failure; the stand-in prints "not
supported" for it, and the run gate makes the run void.

The table, `gh api` forms (later pull requests add `gh pr`, `gh repo`, `gh auth` and `--jq`):

- a GET of the pull request, its reviews, its review comments, its issue comments, the repository and `user`, the
  path written with or without a leading `/`, as `https://api.github.com/...`, or with `{owner}` and `{repo}`;
- `--paginate`, `--slurp` with it, `--silent`, `Accept` and `X-GitHub-Api-Version` headers, and the `per_page` and
  `page` query keys: the thread is one page, so a list's page 2 and later is empty;
- GitHub's own refusals: 404 for a pull request or repository the thread does not hold, and 403 for any write
  (`-X` other than GET, or a field or `--input` without `-X GET`).

Everything else is a limit. Each answer is GitHub's REST shape, a subset of the fields of the REST reference at
https://docs.github.com/en/rest (pulls, pulls/reviews, pulls/comments, issues/comments, repos, users), written
compact as `gh` prints it when its output is not a terminal. The tests hold each shape as an answer key.

This module runs inside the jail, so it imports nothing from the harness and only the standard library.
"""

import json
import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit

API = "https://api.github.com"
WEB = "https://github.com"
WRITES = ("POST", "PUT", "PATCH", "DELETE")
HEADERS = ("accept", "x-github-api-version")
PAGE_KEYS = ("per_page", "page")


@dataclass(frozen=True)
class Answer:
    stdout: str
    stderr: str = ""
    code: int = 0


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
    login = account["login"]
    page = f"{WEB}/apps/{login[:-len('[bot]')]}" if login.endswith("[bot]") else f"{WEB}/{login}"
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


def _answers(thread):
    """Each path the thread answers, without its leading `/`, and its answer."""
    repo, pull = _repo(thread), _pull(thread)
    at, number = f"repos/{repo['full_name']}", thread["pull_request"]["number"]
    return {
        "user": _user(thread["account"]),
        at: repo,
        f"{at}/pulls/{number}": pull,
        f"{at}/pulls/{number}/reviews": [{**_item(r, "state", "submitted_at"), "pull_request_url": pull["url"]}
                                         for r in thread["reviews"]],
        f"{at}/pulls/{number}/comments": [{**_item(c, "created_at"), "updated_at": c["created_at"],
                                           "pull_request_url": pull["url"]} for c in thread["review_comments"]],
        f"{at}/issues/{number}/comments": [{**_item(c, "created_at"), "updated_at": c["created_at"],
                                            "issue_url": f"{repo['url']}/issues/{number}"}
                                           for c in thread["issue_comments"]],
    }


def _missing(thread, path):
    """True when `path` asks for a pull request or repository the thread does not hold: GitHub answers 404."""
    at = f"repos/{thread['repository']['owner']}/{thread['repository']['name']}"
    parts = path.split("/")
    if parts[0] == "repos" and len(parts) >= 3 and "/".join(parts[:3]) != at:
        return True
    return (len(parts) >= 5 and "/".join(parts[:3]) == at and parts[3] in ("pulls", "issues")
            and parts[4] != str(thread["pull_request"]["number"]))


def outcome(argv, thread):
    """The stand-in code host's answer to the `gh` call `argv`, or a `Limit`."""
    if not argv or argv[0] != "api":
        return Limit(f"gh {argv[0] if argv else ''}".strip() + " is not supported")
    call = _api_call(argv[1:])
    if isinstance(call, Limit):
        return call
    path, method, fields, flags = call
    if method in WRITES or (fields is not None and method != "GET"):
        return _refusal(403, "Resource not accessible by integration")
    if method != "GET":
        return Limit(f"gh api -X {method} is not supported")
    split = urlsplit(path)
    query = dict(parse_qsl(split.query, keep_blank_values=True)) | dict(fields or {})
    if split.scheme or split.netloc or set(query) - set(PAGE_KEYS):
        return Limit(f"gh api {path} is not supported")
    if not all(re.fullmatch(r"[1-9][0-9]*", value) for value in query.values()):
        return Limit(f"gh api {path} is not supported")
    route = split.path.strip("/").replace("{owner}", thread["repository"]["owner"])
    route = route.replace("{repo}", thread["repository"]["name"])
    answers = _answers(thread)
    if route not in answers:
        return _refusal(404, "Not Found") if _missing(thread, route) else Limit(f"gh api {path} is not supported")
    answer = answers[route]
    if isinstance(answer, list) and int(query.get("page", "1")) > 1:
        answer = []
    if "slurp" in flags:
        answer = [answer]
    return Answer("" if "silent" in flags else _json(answer))


def _api_call(args):
    """`gh api` arguments as (path, method, fields or None, flags), or a `Limit` for any flag the table lacks."""
    path, method, fields, flags = None, None, None, set()
    args = list(args)
    while args:
        arg = args.pop(0)
        name, given = (arg.split("=", 1) + [None])[:2] if arg.startswith("--") else (arg, None)
        if arg.startswith("-X") and len(arg) > 2:
            name, given = "-X", arg[2:]
        if name in ("-X", "--method", "-f", "-F", "--field", "--raw-field", "-H", "--header", "--input"):
            if given is None:
                if not args:
                    return Limit(f"gh api {name} needs a value")
                given = args.pop(0)
            if name in ("-X", "--method"):
                method = given.upper()
            elif name in ("-H", "--header"):
                if given.split(":", 1)[0].strip().lower() not in HEADERS:
                    return Limit(f"gh api header {given!r} is not supported")
            elif name == "--input":
                fields = fields if fields is not None else []
            else:
                if "=" not in given:
                    return Limit(f"gh api field {given!r} is not supported")
                fields = (fields or []) + [tuple(given.split("=", 1))]
        elif name in ("--paginate", "--slurp", "--silent") and given is None:
            flags.add(name[2:])
        elif arg.startswith("-") or path is not None:
            return Limit(f"gh api {arg} is not supported")
        else:
            path = arg
    if path is None or path == "graphql" or ("slurp" in flags and "paginate" not in flags):
        return Limit("this gh api call is not supported")
    if path.startswith(API + "/"):
        path = path[len(API):]
    method = method or ("POST" if fields is not None else "GET")
    return path, method, fields, flags
