"""The borrowed skills a skill is compared with (doc 11, Rounds, results and labels): the one reader of
`evals/borrowed.json`, a kit part.

One rule: a borrowed skill is pinned by content, not by path. The mapping file names, for each of our skills that
has one, the borrowed folders the borrowed arm installs and the one it pins, each with the hash of its git-tracked
files (`sources.tracked_digest`, the reader of our own skills), and the source, commit and licence they came from.
The judges approve the file with the kit, so the hashes bind the borrowed text: a folder that no longer hashes to
its entry stops the round (`planned`).

- `load(repo)`: {skill: entry} from the file, each entry `{"pin", "source", "commit", "licence", "folders"}`, with
  `folders` as `{name: {"path", "sha256"}}` and `pin` one of them. No file maps no skill.
- `problems(repo, mapping)`: what is wrong with `mapping` in `repo`: a folder that is not a real folder under
  `borrowed/`, or does not hash to its entry, or has no row in `borrowed/README.md` with the entry's source and
  licence and a commit the entry's full commit starts with. `borrowed/README.md` stays the human record.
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
    """{folder under `borrowed/`: (source, short commit, licence)} of the tables in `borrowed/README.md`."""
    found = {}
    for line in (Path(repo) / README).read_text(encoding="utf-8").splitlines():
        if match := ROW.match(line):
            source, commit, licence, folder = match.groups()
            found[folder] = (source, commit, licence)
    return found


def problems(repo, mapping):
    """Each thing wrong with `mapping` (`load`) in `repo`, as a sentence: every folder must be a real folder under
    `borrowed/`, hash to its entry, and have its README row with the entry's source, licence and commit."""
    repo, found = Path(repo), []
    listed = rows(repo) if mapping else {}
    for skill, entry in sorted(mapping.items()):
        for name, one in sorted(entry["folders"].items()):
            where, folder = f"{skill}: {name}", repo / one["path"]
            parts = Path(one["path"]).parts
            if parts[:1] != ("borrowed",) or ".." in parts or Path(one["path"]).is_absolute() or \
                    any((repo / Path(*parts[:i])).is_symlink() for i in range(1, len(parts) + 1)) or \
                    not folder.is_dir() or folder.name != name:
                found.append(f"{where}: {one['path']} is not a real folder named {name} under borrowed/")
                continue
            digest = sources.tracked_digest(folder)
            if digest != one["sha256"]:
                found.append(f"{where}: {one['path']} hashes to {digest}, not {one['sha256']}")
            row = listed.get(Path(*parts[1:]).as_posix())
            if row is None:
                found.append(f"{where}: {README} has no row for {one['path']}")
            elif row[0] != entry["source"] or row[2] != entry["licence"] or not entry["commit"].startswith(row[1]):
                found.append(f"{where}: {README} gives {row[0]} {row[1]} {row[2]}, not the entry's "
                             f"{entry['source']} {entry['commit']} {entry['licence']}")
    return found


def planned(repo, skills):
    """{skill: entry} of each of `skills` that `evals/borrowed.json` maps, as a round's manifest records it. A
    problem in any of them stops the round (`BorrowedError`)."""
    mapping = {skill: entry for skill, entry in load(repo).items() if skill in skills}
    wrong = problems(repo, mapping)
    if wrong:
        raise BorrowedError("; ".join(wrong))
    return mapping
