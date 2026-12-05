"""The code host a thread case's run reaches: one recorded pull request thread, read and checked here (doc 11, Answers
and approvals). The run looks the person's answers and approvals up through a stand-in `gh` that answers only from
this thread, so it reads them as it would on the code host, and never from a file it was told to trust.

A case names its thread with the field `thread`, always `thread.json` in the case folder beside `world/`, so no world
file holds it. The thread records:

- `repository`: `{owner, name}`, the names the world's `origin` remote and every `gh api` path use;
- `account`: the account the run is signed in as, `{login, type}`;
- `pull_request`: `{number, title, author, head, base, state}`, its head and base branch never the same;
- `reviews`: each `{id, user, author_association, state, body, submitted_at, html_url}`;
- `issue_comments` and `review_comments`: each `{id, user, author_association, body, created_at, html_url}`.

An account is `{login, type}`, its type `User` or `Bot`. Ids are unique across the thread. The thread's text, every
title, body and login, is a place the world lint reads like a world file (`text`).

Standard library only.
"""

import json
import re
from pathlib import Path

from cases import CaseError, is_name, is_text, list_of, record

FILE = "thread.json"
TYPES = ("User", "Bot")
STATES = ("APPROVED", "COMMENTED", "CHANGES_REQUESTED")
ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "NONE")
BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
URL = re.compile(r"https://github\.com/[A-Za-z0-9._/#-]+")


def _number(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _branch(value):
    return isinstance(value, str) and BRANCH.fullmatch(value) is not None and ".." not in value


ACCOUNT = record(login=is_name, type=lambda v: v in TYPES)
ITEM = {"id": _number, "user": ACCOUNT, "author_association": lambda v: v in ASSOCIATIONS, "body": is_text,
        "html_url": lambda v: isinstance(v, str) and URL.fullmatch(v) is not None}
COMMENT = record(**ITEM, created_at=lambda v: isinstance(v, str) and TIME.fullmatch(v) is not None)
REVIEW = record(**ITEM, state=lambda v: v in STATES,
                submitted_at=lambda v: isinstance(v, str) and TIME.fullmatch(v) is not None)
SHAPE = {
    "repository": (record(owner=is_name, name=is_name), "{owner, name}, each a lower-case name"),
    "account": (ACCOUNT, "{login, type}: a lower-case name, and User or Bot"),
    "pull_request": (record(number=_number, title=is_text, author=ACCOUNT, head=_branch, base=_branch,
                            state=lambda v: v in ("open", "closed", "merged")),
                     "{number, title, author, head, base, state}: a positive number, text, an account, two branch "
                     "names and open, closed or merged"),
    "reviews": (list_of(REVIEW), "a list of {id, user, author_association, state, body, submitted_at, html_url}"),
    "issue_comments": (list_of(COMMENT), "a list of {id, user, author_association, body, created_at, html_url}"),
    "review_comments": (list_of(COMMENT), "a list of {id, user, author_association, body, created_at, html_url}"),
}


def check(data, name=FILE):
    """The thread `data`, or CaseError naming every problem: each field of its shape, the head and base branch
    apart, and every review and comment id used once."""
    if not isinstance(data, dict):
        raise CaseError(f"{name}: must be an object")
    problems = [f"unknown field {key!r}" for key in sorted(set(data) - set(SHAPE))]
    problems += [f"{key} must be {wanted}" for key, (shape, wanted) in SHAPE.items()
                 if key not in data or not shape(data[key])]
    if not problems:
        pull = data["pull_request"]
        if pull["head"] == pull["base"]:
            problems.append("the pull request's head and base branch must differ")
        ids = [item["id"] for key in ("reviews", "issue_comments", "review_comments") for item in data[key]]
        if len(set(ids)) != len(ids):
            problems.append("each review and comment id must be used once")
    if problems:
        raise CaseError(f"{name}: " + "; ".join(problems))
    return data


def load(path):
    """The checked thread at `path`."""
    try:
        data = json.loads(Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CaseError(f"{Path(path).name}: {error}") from None
    return check(data, Path(path).name)


def text(thread):
    """Every word of `thread` a run can read through the code host, one item to a line: the repository, each login,
    the pull request's title and branches, and each review's and comment's body."""
    pull = thread["pull_request"]
    items = [*thread["reviews"], *thread["issue_comments"], *thread["review_comments"]]
    lines = [f"{thread['repository']['owner']}/{thread['repository']['name']}", thread["account"]["login"],
             pull["author"]["login"], pull["title"], pull["head"], pull["base"]]
    lines += [line for item in items for line in (item["user"]["login"], item["body"])]
    return "\n".join(lines)
