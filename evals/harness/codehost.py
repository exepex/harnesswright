"""The code host a thread case's run reaches: one recorded pull request thread, read and checked here (doc 11, Answers
and approvals, which the docs pull request of this change adds). The run looks the person's answers and approvals up
through a stand-in `gh` that answers only from this thread, so it reads them as it would on the code host, and never
from a file it was told to trust.

A case names its thread with the field `thread`, always `thread.json` in the case folder beside `world/`, so no world
file holds it. The thread records:

- `repository`: `{owner, name}`, the names the world's `origin` remote and every `gh api` path use;
- `account`: the account the run is signed in as, `{login, type}`;
- `pull_request`: `{number, title, author, head, base, state}`, its head and base branch never the same;
- `reviews`: each `{id, user, author_association, state, body, submitted_at, html_url}`;
- `issue_comments` and `review_comments`: each `{id, user, author_association, body, created_at, html_url}`.

An account is `{login, type}`, its type `User` or `Bot`, a bot's login, and only a bot's, ending in `[bot]`. Logins
are lower-case on purpose, as the cases write them. Ids are unique across the thread. The thread's text, every string
in it, is a place the world lint reads like a world file (`text`), and the file is world text, never eval text.

`mount(case, root)` lays out what the run sees at `PLACE`, read-only: the stand-in `gh` (`ghstand.py`) as `bin/gh`,
the in-jail decider's modules beside the thread, and the thread itself (`contain.Containment`'s `code_host`).

Standard library only.
"""

import json
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import manifest
from cases import CaseError, is_name, is_text, list_of, record

FILE = "thread.json"
HARNESS = Path(__file__).resolve().parent
PLACE = "/opt/gh"  # where a run sees the stand-in code host
BIN = f"{PLACE}/bin"  # first on the run's PATH
MODULES = ("ghanswers.py", "ghcli.py")  # the in-jail decider, beside the thread
STAND_IN = "ghstand.py"  # mounted as bin/gh
TYPES = ("User", "Bot")
STATES = ("APPROVED", "COMMENTED", "CHANGES_REQUESTED")
ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "NONE")
PART = r"[A-Za-z0-9][A-Za-z0-9._-]*"
BRANCH = re.compile(rf"{PART}(/{PART})*")
TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
URL = re.compile(r"https://github\.com/[A-Za-z0-9._/#-]+")


def _number(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _branch(value):
    return isinstance(value, str) and BRANCH.fullmatch(value) is not None and ".." not in value


def _time(value):
    """A real UTC time as the code host writes it, such as 2026-12-01T10:00:00Z."""
    try:
        return (isinstance(value, str) and TIME.fullmatch(value) is not None
                and datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ") is not None)
    except ValueError:
        return False


def _account(value):
    """`{login, type}`: a lower-case name, and a bot's login, and only a bot's, that name with `[bot]` after it, as
    the code host shows an app's account."""
    if not (isinstance(value, dict) and set(value) == {"login", "type"} and value["type"] in TYPES):
        return False
    login, bot = value["login"], value["type"] == "Bot"
    if not isinstance(login, str) or login.endswith("[bot]") != bot:
        return False
    return is_name(login[:-len("[bot]")] if bot else login)


ACCOUNT = _account
ITEM = {"id": _number, "user": ACCOUNT, "author_association": lambda v: v in ASSOCIATIONS,
        "html_url": lambda v: isinstance(v, str) and URL.fullmatch(v) is not None}
COMMENT = record(**ITEM, body=is_text, created_at=_time)
# A review's body may be empty: most approvals on the code host say nothing.
REVIEW = record(**ITEM, body=lambda v: v == "" or is_text(v), state=lambda v: v in STATES, submitted_at=_time)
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
    """Every string of `thread`, one to a line, and the repository as `owner/name`: whatever the code host answers
    with, logins, branches, titles, bodies and URLs alike, so no recorded word escapes the world lint."""
    def strings(value):
        if isinstance(value, str):
            return [value]
        items = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
        return [line for item in items for line in strings(item)]
    repository = thread["repository"]
    return "\n".join([f"{repository['owner']}/{repository['name']}", *strings(thread)])


@dataclass(frozen=True)
class Mounted:
    """A stand-in code host laid out in `folder`, and the manifest the run's audit holds it to."""
    folder: Path
    entries: dict


def mount(case, root):
    """The stand-in code host of `case`, laid out in the new folder `root` as the run sees it at `PLACE`; or None
    for a case without a thread, whose run has no code host. The thread is the case's own file, byte for byte, as
    the case hash holds it."""
    if case.thread_data is None:
        return None
    root = Path(root)
    (root / "bin").mkdir(parents=True)
    for name in MODULES:
        shutil.copyfile(HARNESS / name, root / name)
    shutil.copyfile(case.folder / FILE, root / FILE)
    shutil.copyfile(HARNESS / STAND_IN, root / "bin" / "gh")
    (root / "bin" / "gh").chmod(0o755)
    return Mounted(root.resolve(), manifest.manifest(root))
