"""The borrowed skills a skill is compared with (doc 11, Rounds, results and labels): the one reader of
`evals/borrowed.json`, a kit part.

One rule: a borrowed skill is pinned by content, not by path. The mapping file names, for each of our skills that
has one, the borrowed folders the borrowed arm installs and the one it pins, each with the hash of its git-tracked
files (`sources.tracked_digest`, the reader of our own skills), and the source, commit and licence they came from.
The judges approve the file with the kit, so the hashes bind the borrowed text: a folder that no longer hashes to
its entry stops the round (`planned`).

- `load(repo)`: {skill: entry} from the file, each entry `{"pin", "source", "commit", "licence", "folders"}`, with
  `folders` as `{name: {"path", "sha256"}}` and `pin` one of them. No file maps no skill.
- `problems(repo, mapping)`: what is wrong with `mapping` in `repo`. One allow rule: a folder's path is exactly
  `borrowed/` and the folder column of one row of `borrowed/README.md`, the row gives the entry's source and licence
  and a commit the entry's full commit starts with, the path is a real folder named as the entry names it, with no
  link on the way, and it hashes to the entry. `borrowed/README.md` stays the human record.
- `planned(repo, skills)`: the entries of the planned `skills` that have one, as the manifest records them whole
  (`rounds.plan`), after `problems` finds none.

Standard library only.
"""

import json
import re
from pathlib import Path

import sources
from cases import REPO, is_name

FILE = "evals/borrowed.json"
README = "borrowed/README.md"
FIELDS = ("pin", "source", "commit", "licence", "folders")
ROW = re.compile(r"\|\s*([^|]+?)\s*\|\s*([0-9a-f]{7,40})\s*\|[^|]*\|\s*([^|]+?)\s*\|\s*`([^`]+)`\s*\|")


class BorrowedError(RuntimeError):
    """A mapping file that cannot be read, or a borrowed folder that does not match it, with the reason."""


def load(repo=REPO):
    """{skill: entry} from `evals/borrowed.json` in `repo`, each entry of the shape the module names."""
    path = Path(repo) / FILE
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise BorrowedError(f"{FILE}: {error}") from None
    if not isinstance(data, dict) or not all(is_name(skill) and _entry(entry) for skill, entry in data.items()):
        raise BorrowedError(f"{FILE}: must map each skill to {{{', '.join(FIELDS)}}}, with folders as "
                            "{name: {path, sha256}} and pin one of them, and the full commit")
    return dict(sorted(data.items()))


def _entry(entry):
    """Whether `entry` has the shape of one skill's mapping."""
    if not isinstance(entry, dict) or sorted(entry) != sorted(FIELDS):
        return False
    folders = entry["folders"]
    return (all(isinstance(entry[field], str) and entry[field] for field in ("source", "licence"))
            and isinstance(entry["commit"], str) and sources.COMMIT.fullmatch(entry["commit"]) is not None
            and isinstance(folders, dict) and entry["pin"] in folders
            and all(is_name(name) and isinstance(one, dict) and sorted(one) == ["path", "sha256"]
                    and isinstance(one["path"], str) and isinstance(one["sha256"], str)
                    for name, one in folders.items()))


def rows(repo=REPO):
    """{`borrowed/` and a folder: [(source, short commit, licence)], one per row naming it} of the tables in
    `borrowed/README.md`; none when there is no README."""
    found, path = {}, Path(repo) / README
    if not path.is_file():
        return found
    for line in path.read_text(encoding="utf-8").splitlines():
        if match := ROW.match(line):
            source, commit, licence, folder = match.groups()
            found.setdefault(f"borrowed/{folder}", []).append((source, commit, licence))
    return found


def problems(repo, mapping):
    """Each thing wrong with `mapping` (`load`) in `repo`, as a sentence: every folder must be a real folder under
    `borrowed/`, hash to its entry, and have its README row with the entry's source, licence and commit."""
    repo, found = Path(repo), []
    listed = rows(repo) if mapping else {}
    for skill, entry in sorted(mapping.items()):
        for name, one in sorted(entry["folders"].items()):
            where, path = f"{skill}: {name}", one["path"]
            named = listed.get(path, [])
            if len(named) != 1:  # the one allowed spelling of a path is the README's, so one folder pins one way
                found.append(f"{where}: {README} has {len(named)} rows for {path}, not one")
                continue
            source, commit, licence = named[0]
            if (source, licence) != (entry["source"], entry["licence"]) or not entry["commit"].startswith(commit):
                found.append(f"{where}: {README} gives {source} {commit} {licence}, not the entry's "
                             f"{entry['source']} {entry['commit']} {entry['licence']}")
            parts = path.split("/")
            if ".." in parts or parts[-1] != name or not (repo / path).is_dir() or \
                    any((repo / "/".join(parts[:i])).is_symlink() for i in range(1, len(parts) + 1)):
                found.append(f"{where}: {path} is not a real folder named {name}")
                continue
            digest = sources.tracked_digest(repo / path)
            if digest != one["sha256"]:
                found.append(f"{where}: {path} hashes to {digest}, not {one['sha256']}")
    return found


def planned(repo, skills):
    """{skill: entry} of each of `skills` that `evals/borrowed.json` maps, as a round's manifest records it. A
    problem in any of them stops the round (`BorrowedError`)."""
    mapping = {skill: entry for skill, entry in load(repo).items() if skill in skills}
    wrong = problems(repo, mapping)
    if wrong:
        raise BorrowedError("; ".join(wrong))
    return mapping
