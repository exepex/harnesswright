"""The kit parts that list what each skill is held to, each read by one function here: its kind (`kinds`), the
pressure situations its cases must cover (`situations`), the skills it takes files from (`handoffs`) and the script
checks that run harnesswright's own checks (`own_checks`). A plan cannot set any of them.

Standard library only.
"""

import json
from pathlib import Path

from cases import (CHECK, CHECK_NAME, REPO, SITUATIONS, SKILL_KINDS, CaseError, is_name, is_path, is_text, list_of,
                   record)

SITUATION_FILE = REPO / "evals" / "situations.json"  # the situations each skill's cases must cover
KIND_FILE = REPO / "evals" / "kinds.json"  # each skill's kind (doc 12, Skill kinds)
OWN_CHECK_FILE = REPO / "evals" / "own-checks.json"  # the checks that run harnesswright's own (doc 12, Worlds by kind)
HANDOFF_FILE = REPO / "evals" / "handoffs.json"  # the skills each skill takes files from (doc 12, Hand-offs)


def situations(path=SITUATION_FILE):
    """{skill: [situations that apply to it]} from the situation file, a kit part the judges approve: for each skill,
    `applies`, the situations its cases must cover, and `left_out`, each other situation with the reason a judge
    accepted. Every situation of `SITUATIONS` is in exactly one of the two, so none is left out unseen. With no file,
    no skill is listed, so every label stays `incomplete`."""
    if not Path(path).exists():
        return {}
    try:
        data = json.loads(Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CaseError(f"{Path(path).name}: {error}") from None
    if not isinstance(data, dict):
        raise CaseError(f"{Path(path).name}: must be an object of skills")
    found = {}
    for skill, entry in sorted(data.items()):
        shaped = record(applies=list_of(lambda v: v in SITUATIONS), left_out=lambda v: isinstance(v, dict) and all(
            is_text(reason) for reason in v.values()))(entry)
        if not (is_name(skill) and shaped and sorted([*entry["applies"], *entry["left_out"]]) == sorted(SITUATIONS)):
            raise CaseError(f"{Path(path).name}: {skill} must give {{applies: [situations], left_out: {{situation: "
                            f"reason}}}}, with each of {SITUATIONS} in exactly one")
        found[skill] = sorted(entry["applies"])
    return found


def handoffs(path=HANDOFF_FILE):
    """{skill: {from skill: {file, check}}} from the hand-off file, a kit part the judges approve: for each skill,
    `from`, each skill it takes output from, with that output's contract path in the run folder (doc 06), a file or
    a folder, and the script check `{name, args}` that holds it to its contract; or `none`, with the reason a judge
    accepted that it takes none, read as {}. A pair is listed only with its check. A skill the file does not list
    is not in the result, so its label stays `incomplete`. With no file, no skill is listed."""
    if not Path(path).exists():
        return {}
    try:
        data = json.loads(Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CaseError(f"{Path(path).name}: {error}") from None
    if not isinstance(data, dict):
        raise CaseError(f"{Path(path).name}: must be an object of skills")
    pair = record(file=is_path, check=CHECK)
    takes = record(**{"from": lambda v: isinstance(v, dict) and bool(v) and all(
        is_name(name) and pair(entry) for name, entry in v.items())})
    found = {}
    for skill, entry in sorted(data.items()):
        if not (is_name(skill) and (takes(entry) or record(none=is_text)(entry))):
            raise CaseError(f"{Path(path).name}: {skill} must give {{from: {{skill: {{file, check: {{name, "
                            "args}}}}}}}} or {none: reason}")
        found[skill] = dict(sorted(entry.get("from", {}).items()))
    return found


def kinds(path=KIND_FILE):
    """{skill: kind} from the kind file, a kit part the judges approve: the one reader of a skill's kind (doc 12,
    Skill kinds), each `team` or `internal`. A plan cannot set one. With no file, no skill has a kind, so every
    label stays `incomplete`."""
    if not Path(path).exists():
        return {}
    try:
        data = json.loads(Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CaseError(f"{Path(path).name}: {error}") from None
    if not isinstance(data, dict) or not all(is_name(skill) and kind in SKILL_KINDS for skill, kind in data.items()):
        raise CaseError(f"{Path(path).name}: must be an object of skills, each {' or '.join(SKILL_KINDS)}")
    return dict(sorted(data.items()))


def own_checks(path=OWN_CHECK_FILE):
    """The names of the script checks of `evals/checks/` that run harnesswright's own checks, from a kit part: the
    one list of them. An internal skill's task case counts only with a contract expectation one of them checks
    (`verdicts.decide`). With no file, no check counts."""
    if not Path(path).exists():
        return []
    try:
        data = json.loads(Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CaseError(f"{Path(path).name}: {error}") from None
    if not isinstance(data, list) or not all(isinstance(name, str) and CHECK_NAME.fullmatch(name) for name in data):
        raise CaseError(f"{Path(path).name}: must be a list of check names")
    return sorted(set(data))
