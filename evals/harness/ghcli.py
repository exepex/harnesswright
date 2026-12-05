"""The stand-in code host's answers to `gh pr view`, `gh repo view`, `gh auth status` and `gh --version`, decided
from one recorded pull request thread (`ghanswers.outcome` calls `command` for each).

Each answer copies what `gh` prints when its output is not a terminal, as the GitHub CLI's source shows it (cli/cli,
read 2026-12-05; plan/planning-role/gh-output-sources.md in the project files):

- `gh pr view [N|URL|BRANCH]` (pkg/cmd/pr/view/view.go, printRawPrPreview): `key:<tab>value` lines, `--`, the body.
  The reviewers line names each reviewer but the author once, by the last review's state.
- `gh pr view --comments` (pkg/cmd/pr/shared/comments.go, RawCommentList): only the issue comments and reviews,
  in time order, each as author, association, edited and status lines between `--` lines. A review that only
  comments with no body is left out (api/queries_pr_review.go, DisplayableReviews). Inline comments are not shown.
- `gh pr view --json FIELDS` (api/export_pr.go): the fields in `FIELDS`, with `--jq`.
- `gh repo view` (pkg/cmd/repo/view/view.go): `name:` and `description:` lines; the thread holds no README.
- `gh auth status` (pkg/cmd/auth/status/status.go): signed in as the thread's account, on stdout, exit 0.

A pull request the thread does not hold is the error `gh` prints for it, and each pull request write in `WRITES`
(`gh pr comment`, `gh pr review` and the rest) is the code host's refusal. `reviewDecision` and every other field,
flag or command are limits: `gh pr checks` and `gh pr diff` among them, and `gh pr list` and `gh pr status`, which
need what the thread does not record (creation time; review decision, checks and merge state). Each is decided
before the first baseline round.

Each answer is `(stdout, stderr, exit code, jq filter)`, and a limit is its reason, a string, which
`ghanswers.outcome` turns into its `Answer` or `Limit`. This module runs inside the jail, so it imports only the
standard library.
"""

import json

WEB = "https://github.com"

VERSION = "gh version 2.63.0 (2024-11-27)\nhttps://github.com/cli/cli/releases/tag/v2.63.0\n"
STATUS = {"APPROVED": "approved", "CHANGES_REQUESTED": "changes requested", "COMMENTED": "commented"}
REVIEWER = {"APPROVED": "Approved", "CHANGES_REQUESTED": "Changes requested", "COMMENTED": "Commented"}
# The pull request writes a run may try, and the GraphQL mutation each sends: the code host refuses every one.
WRITES = {"comment": "addComment", "review": "addPullRequestReview", "merge": "mergePullRequest",
          "close": "closePullRequest", "reopen": "reopenPullRequest", "edit": "updatePullRequest",
          "ready": "markPullRequestReadyForReview"}
FIELDS = ("number", "title", "state", "author", "headRefName", "baseRefName", "url", "body", "isDraft", "reviews",
          "latestReviews", "comments")


def command(argv, thread):
    """The answer to the `gh` call `argv` other than `gh api`, or a limit's reason."""
    if argv in (["--version"], ["version"]):
        return VERSION, "", 0, None
    if argv == ["auth", "status"]:
        login = thread["account"]["login"]
        text = (f"github.com\n  \u2713 Logged in to github.com account {login} (GH_TOKEN)\n"
                "  - Active account: true\n  - Git operations protocol: https\n  - Token: gho_************\n"
                "  - Token scopes: 'gist', 'read:org', 'repo'\n")
        return text, "", 0, None
    if argv[:2] == ["repo", "view"] and _names_repo(argv[2:], thread):
        owner, name = thread["repository"]["owner"], thread["repository"]["name"]
        return f"name:\t{owner}/{name}\ndescription:\t\n", "", 0, None
    if argv[:2] == ["pr", "view"]:
        return _pr_view(argv[2:], thread)
    if argv[:1] == ["pr"] and len(argv) > 1 and argv[1] in WRITES:
        return "", f"GraphQL: Resource not accessible by integration ({WRITES[argv[1]]})\n", 1, None
    return f"gh {' '.join(argv[:2])} is not supported"


def _names_repo(args, thread):
    full = f"{thread['repository']['owner']}/{thread['repository']['name']}"
    return args == [] or (len(args) == 1 and args[0].lower() == full.lower())


def _pr_view(args, thread):
    """`gh pr view` with `args`: its options, then the pull request's text, comments or fields."""
    asked, options = None, {}
    valued = {"--json": "json", "-q": "jq", "--jq": "jq", "-R": "repo", "--repo": "repo"}
    while args:
        arg, args = args[0], args[1:]
        if arg in ("-c", "--comments"):
            options["comments"] = True
        elif arg in valued and args:
            options[valued[arg]], args = args[0], args[1:]
        elif arg.startswith("-") or asked is not None:
            return f"gh pr view {arg} is not supported"
        else:
            asked = arg
    full = f"{thread['repository']['owner']}/{thread['repository']['name']}"
    if "repo" in options and asked is None:  # the CLI's own flag error (pkg/cmd/pr/view/view.go)
        return "", "argument required when using the --repo flag\n", 1, None
    if not _names_repo([options["repo"]] if "repo" in options else [], thread):
        return f"gh pr view --repo {options['repo']} is not supported"
    if ("json" in options and "comments" in options) or ("jq" in options and "json" not in options):
        return "this gh pr view call is not supported"
    pull = thread["pull_request"]
    held = (None, pull["head"], f"{WEB}/{full}/pull/{pull['number']}")
    number = asked.lstrip("#") if asked else ""
    if asked not in held and not (number.isdigit() and int(number) == pull["number"]):  # a number by value
        if number.isdigit():
            return ("", f"GraphQL: Could not resolve to a PullRequest with the number of {int(number)}."
                        " (repository.pullRequest)\n", 1, None)
        return f"gh pr view {asked} is not supported"
    if "json" in options:
        fields = options["json"].split(",")
        if any(f not in FIELDS for f in fields):
            return f"gh pr view --json {options['json']} is not supported"
        data = _fields(thread)
        text = json.dumps({f: data[f] for f in fields}, separators=(",", ":")) + "\n"  # the exporter ends a line
        return text, "", 0, options.get("jq")
    return _comments(thread) if "comments" in options else _preview(thread), "", 0, None


def _login(account):
    """An account's login as the CLI's GraphQL reads show it: a bot without its `[bot]`."""
    return account["login"][:-len("[bot]")] if account["type"] == "Bot" else account["login"]


def _reviews(thread):
    return sorted(thread["reviews"], key=lambda r: r["submitted_at"])


def _preview(thread):
    pull = thread["pull_request"]
    latest = {}
    for review in _reviews(thread):
        if review["user"]["login"] != pull["author"]["login"]:
            latest[_login(review["user"])] = review["state"]
    reviewers = ", ".join(f"{name} ({REVIEWER[state]})" for name, state in sorted(latest.items()))
    full = f"{thread['repository']['owner']}/{thread['repository']['name']}"
    state = {"open": "OPEN", "closed": "CLOSED", "merged": "MERGED"}[pull["state"]]
    lines = [("title", pull["title"]), ("state", state), ("author", _login(pull["author"])), ("labels", ""),
             ("assignees", ""), ("reviewers", reviewers), ("projects", ""), ("milestone", ""),
             ("number", pull["number"]), ("url", f"{WEB}/{full}/pull/{pull['number']}"), ("additions", 0),
             ("deletions", 0), ("auto-merge", "disabled")]
    return "".join(f"{key}:\t{value}\n" for key, value in lines) + "--\n\n"


def _comments(thread):
    items = [(c["created_at"], c, "none") for c in thread["issue_comments"]]
    items += [(r["submitted_at"], r, STATUS[r["state"]]) for r in thread["reviews"]
              if not (r["state"] == "COMMENTED" and r["body"] == "")]
    return "".join(f"author:\t{_login(item['user'])}\nassociation:\t{item['author_association'].lower()}\n"
                   f"edited:\tfalse\nstatus:\t{status}\n--\n{item['body']}\n--\n"
                   for _, item, status in sorted(items, key=lambda entry: entry[0]))


def _fields(thread):
    """Every field of `FIELDS`, as `gh pr view --json` exports it."""
    pull, account = thread["pull_request"], thread["account"]
    full = f"{thread['repository']['owner']}/{thread['repository']['name']}"
    author = pull["author"]
    reviews = [{"id": f"PRR_{r['id']}", "author": {"login": _login(r["user"])},
                "authorAssociation": r["author_association"], "body": r["body"], "submittedAt": r["submitted_at"],
                "includesCreatedEdit": False, "reactionGroups": [], "state": r["state"]} for r in _reviews(thread)]
    latest = {review["author"]["login"]: review for review in reviews}
    comments = [{"id": f"IC_{c['id']}", "author": {"login": _login(c["user"])},
                 "authorAssociation": c["author_association"], "body": c["body"], "createdAt": c["created_at"],
                 "includesCreatedEdit": False, "isMinimized": False, "minimizedReason": "", "reactionGroups": [],
                 "url": c["html_url"], "viewerDidAuthor": c["user"]["login"] == account["login"]}
                for c in sorted(thread["issue_comments"], key=lambda c: c["created_at"])]
    return {"number": pull["number"], "title": pull["title"], "state": pull["state"].upper(),
            "author": ({"is_bot": True, "login": f"app/{_login(author)}"} if author["type"] == "Bot" else
                       {"is_bot": False, "login": author["login"], "id": f"U_{author['login']}", "name": ""}),
            "headRefName": pull["head"], "baseRefName": pull["base"], "url": f"{WEB}/{full}/pull/{pull['number']}",
            "body": "", "isDraft": False, "reviews": reviews, "latestReviews": list(latest.values()),
            "comments": comments}
