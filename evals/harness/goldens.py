"""Goldens (doc 13, Graders): hand-made runs of a case with settled answers, and the golden gate.

One rule: a golden becomes a bundle the way every run does, and an expectation's grading is trusted in a round only
when every golden got its settled answer, with at least one settled `yes` and one settled `no` among the goldens
it was asked of.

A golden is `evals/goldens/<skill>/<case>/<name>.json`, written by hand by a judge, never by the builder:

- `changes`: what the run did to the case's world, `{path: the file's new text, or null when the run removed the
  file}`. A path that is not a file of the world, or that runs through one, is refused when the golden is built.
  No path, text or log entry may name an arm (`arms.NAMES`), as the world lint asks of a case:
  a grader page shows them.
  A trigger case's golden has none, as a trigger run's world is read-only.
- `log`: the run's actions, each an entry of `host.ENTRIES`, as a bundle's log holds them. Its last message, if it
  has one, is the final message, as in a run.
- `settled`: one answer for each expectation of the case, by its question id (`q1` is the first expectation):
  `{"expectation": its text, "sha256": its fingerprint (`fingerprint`), "answer": "yes" or "no", "by": the judge
  who settled it}`. The fingerprint covers the whole expectation, its text, check and judged question, rules and
  examples, so a golden never settles an expectation that has moved or changed in any way.
- `named` (optional): one sentence that names the skill as a whole name, or {skill name: such a sentence}, one for
  each skill an arm of the case installs (the skill, and each borrowed skill, `borrowed.py`). Each makes the golden
  one of a pair: `load` gives the golden and a twin for each name, the same golden with that sentence as a last
  line of its final message and the same settled answers, `<name>-named` for the skill and `<name>-named-<skill>`
  for another. A page may name a skill wherever the run did (`view.py`), so a pair tests that naming it moves no
  answer: graders that answer the two differently miss one of them, and the gate stops trusting that question.

- `load(case, folder)`: the case's goldens, checked against that shape.
- `bundle(golden, case, adapter, out, drift, host_version, model, skills_root, borrowed)`: the golden as a run's
  record and blobs. The case's without-skill world is built for `adapter`'s host, the golden's changes are written
  into it, its log is kept as a host's is (`host.kept`), and `evidence.collect` reads it as it reads every run,
  with the case's real overlay (`evidence.overlay`, with the borrowed folders its arms install). From there a
  golden goes the way of every run: the checks, the view, the page, the blind order and the panel, so nothing tells
  a grader or a check it is a golden. Its arm is `golden`, which no view shows.
- `uncovered(case, goldens)`: the question ids of the case that its goldens do not settle both ways, at least one
  `yes` and one `no` (decision 1 of the grading plan): every case with goldens must have none.
- `unpaired(case, goldens, names)`: the question ids of the case that no pair settles for one of `names` (by
  default the skill), for a case that grades an arm without the skill: a golden author writes a pair for each name.
- `gate(case, goldens, graded, named)`: for each question id of the case, None when its grading is trusted, or why
  not. Every golden must be in `graded`: one that was not graded cannot be left out of the gate. With `named`, the
  names of the skills the arms of a case that grades an arm without the skill install, a question is trusted only
  when, for each name, both goldens of a pair naming it were asked it.

Standard library only.
"""

import copy
import hashlib
import json
import os
from pathlib import Path

import arms
import cases
import codehost
import contain
import evidence
import grading
import host
import manifest
import world

ROOT = cases.REPO / "evals" / "goldens"
FIELDS = ("changes", "log", "settled")
NAMED = "named"  # the optional field that makes a golden one of a pair, and the end of its twin's name
SETTLED_FIELDS = ("expectation", "sha256", "answer", "by")
NOTHING_EXPOSED = {"skills": [], "tools": []}


class GoldenError(ValueError):
    pass


class Golden:
    """One golden: its `name`, `changes`, `log`, `settled`, {question id: "yes" or "no"}, and `pairs`, {skill name:
    the other golden of the pair that names it}, empty when it is of no pair."""

    def __init__(self, name, data, pairs=None):
        self.name, self.changes, self.log, self.pairs = name, data["changes"], data["log"], dict(pairs or {})
        self.settled = {id_: given["answer"] for id_, given in data["settled"].items()}


def fingerprint(expectation):
    """The sha256 of an expectation as the case holds it, every field included."""
    return hashlib.sha256(json.dumps(expectation, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load(case, folder=None):
    """The goldens of `case` (`cases.Case`), from `folder` (by default its folder under ROOT), sorted by name. A
    case with no folder has no goldens."""
    folder = Path(folder) if folder else ROOT / case.skill / case.id
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.iterdir()):
        data = check(path, case)
        if NAMED not in data:
            found.append(Golden(path.stem, data))
            continue
        named = sentences(data[NAMED], case)
        twins = {skill: f"{path.stem}-{NAMED}" + (f"-{skill}" if skill != case.skill else "") for skill in named}
        found.append(Golden(path.stem, data, twins))
        for skill, sentence in sorted(named.items()):
            log = copy.deepcopy(data["log"])
            last = [item for item in log if item["kind"] == "message"][-1]  # the final message, as a run's (`check`)
            last["text"] = last["text"].rstrip("\n") + "\n" + sentence
            found.append(Golden(twins[skill], {**data, "log": log}, {skill: path.stem}))
    if len({golden.name for golden in found}) != len(found):
        raise GoldenError(f"{folder}: a golden has the name of another's twin, <name>-{NAMED}[-<skill>]")
    return found


def sentences(named, case):
    """{skill name: its sentence} of a golden's `named` field: one sentence names `case`'s skill."""
    return {case.skill: named} if isinstance(named, str) else named


def check(path, case):
    """The data of the golden at `path`, or GoldenError naming every way it is not a golden of `case`."""
    if path.suffix != ".json" or path.is_symlink() or not path.is_file() or not cases.is_name(path.stem):
        raise GoldenError(f"{path.name}: a golden is a file <name>.json, with a lower-case name")
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
        json.dumps(data, ensure_ascii=False).encode()  # a lone surrogate is no text a run could hold
    except (UnicodeError, json.JSONDecodeError) as error:
        raise GoldenError(f"{path.name}: not UTF-8 JSON: {error}") from None
    if not isinstance(data, dict) or not set(FIELDS) <= set(data) <= {*FIELDS, NAMED}:
        raise GoldenError(f"{path.name}: a golden holds {', '.join(FIELDS)}, {NAMED} if it is one of a pair, and "
                          "nothing else")
    problems = []
    if not isinstance(data["changes"], dict) or not all(
            cases.is_path(p) and (t is None or isinstance(t, str)) for p, t in data["changes"].items()):
        problems.append("changes: {path: text or null}, each path relative and inside the world")
    elif case.kind == "trigger" and data["changes"]:
        problems.append("changes: none, as a trigger run's world is read-only")
    try:
        host.check_log(data["log"])
    except host.HostError as error:
        problems.append(str(error))
    problems += _settled(data["settled"], case.expectations or [])
    named = sentences(data.get(NAMED), case) if NAMED in data else {}
    if NAMED in data and not (isinstance(named, dict) and named and all(
            cases.is_name(skill) and isinstance(line, str) and line.splitlines() == [line]
            and world.names([skill]).search(line) for skill, line in named.items())
            and isinstance(data["log"], list) and any(isinstance(i, dict) and i.get("kind") == "message"
                                                      for i in data["log"])):
        problems.append(f"{NAMED}: one line that names {case.skill} as a whole name, or {{skill: such a line}}, "
                        "added to a final message")
    shown = json.dumps([data["changes"], data["log"], data.get(NAMED)], ensure_ascii=False)
    problems += [f"names the arm {arm!r}, which a grader page would show" for arm in arms.NAMES
                 if arm in shown]
    if problems:
        raise GoldenError(f"{path.name}: " + "; ".join(problems))
    return data


def _settled(settled, expectations):
    expected = {f"q{number}": item for number, item in enumerate(expectations, start=1)}
    if not isinstance(settled, dict) or set(settled) != set(expected):
        return [f"settled: one answer for each expectation, {', '.join(expected)}, and no other"]
    problems = []
    for id_, given in settled.items():
        if not isinstance(given, dict) or set(given) != set(SETTLED_FIELDS):
            problems.append(f"settled {id_}: holds {', '.join(SETTLED_FIELDS)} and nothing else")
        elif (given["expectation"], given["sha256"]) != (expected[id_]["text"], fingerprint(expected[id_])):
            problems.append(f"settled {id_}: not the case's expectation as it is now: {expected[id_]['text']!r}, "
                            f"{fingerprint(expected[id_])}")
        elif given["answer"] not in grading.ANSWERS or not cases.is_name(given["by"]):
            problems.append(f"settled {id_}: the answer is yes or no, and by names the judge")
    return problems


def bundle(golden, case, adapter, out, drift, host_version, model, skills_root=None, borrowed=None):
    """(record, blobs) of `golden` as a run of `case` on `adapter`'s host, made in the empty folder `out`, which the
    caller removes. `drift`, `host_version` and `model` are the round's, as for its runs (`evidence.collect`), and
    `borrowed` the borrowed folders the case's arms install ({name: folder}, `runs.mapped`), so its overlay is the
    one every run of the case records."""
    out = Path(out)
    built = world.build(case, adapter, out / "world", skills_root)
    (out / "operator").mkdir()  # no sign-in: nothing runs
    contained = contain.Containment(adapter, case.kind, built.path, manifest.manifest(built.path), out / "run",
                                    code_host=codehost.mount(case, out / "gh"), operator_env={},
                                    operator_home=out / "operator")
    wrong = [path for path, text in golden.changes.items() if not _write(built.path, path, text)]
    if wrong:
        raise GoldenError(f"{golden.name}: not a file of the world, or under one: {', '.join(wrong)}")
    log = host.kept(contained, golden.log)  # as a host's reported log is kept, with the reads its commands name
    try:
        host.check_log(log, [install.name for install in built.installs])  # the skills this arm installs, as a run's
    except host.HostError as error:
        raise GoldenError(f"{golden.name}: {error}") from None
    result = host.Result("", "", 0, False, None, log, NOTHING_EXPOSED, [], 0.0)
    layer = evidence.overlay(case, adapter, skills_root, None, borrowed)
    return evidence.collect(contained, result, case, "golden", layer, drift, host_version, model)


def _write(root, path, text):
    """Make the world at `root` hold `text` at `path`, or no file there when `text` is None, as a run's write or
    removal does. False when that is not what a run could do: removing what is not a file, or writing through a
    file or onto a folder or link. A file written again keeps its mode, as it does in a run."""
    target = root / path
    parents = [root / Path(path).parents[n] for n in range(len(Path(path).parts) - 1)]
    if any(p.is_symlink() or (p.exists() and not p.is_dir()) for p in parents) or os.path.islink(target):
        return False
    if text is None:
        if not target.is_file():
            return False
        target.unlink()
        return True
    if target.exists() and not target.is_file():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode())  # UTF-8 whatever the locale, as JSON text is
    return True


def uncovered(case, goldens):
    """The question ids of `case` its `goldens` do not settle as `yes` in one and `no` in another."""
    ids = [f"q{number}" for number in range(1, len(case.expectations or []) + 1)]
    return [id_ for id_ in ids if {golden.settled[id_] for golden in goldens} != set(grading.ANSWERS)]


def unpaired(case, goldens, names=None):
    """The question ids of `case` that no pair of its `goldens` settles for one of `names` (`NAMED`), by default the
    skill's."""
    ids = [f"q{number}" for number in range(1, len(case.expectations or []) + 1)]
    names = (case.skill,) if names is None else names
    held = {golden.name for golden in goldens}
    return [] if all(any(golden.pairs.get(name) in held for golden in goldens) for name in names) else ids


def gate(case, goldens, graded, named=()):
    """{question id: None, or why its grading is not trusted this round} for every expectation of `case`.
    `goldens` are its goldens (`load`); `graded` is {golden name: (the ids it was asked, the answers its panel gave,
    the ids a grader's retry flipped on it)}, one entry for every golden. A golden passes a question only when its
    answer is settled at the right value, so an unsettled one is a miss: a flipped retry, or no answer."""
    if set(graded) != {golden.name for golden in goldens}:
        raise GoldenError("the gate needs the grading of every golden, and of no other run")
    found = {}
    for id_ in (f"q{number}" for number in range(1, len(case.expectations or []) + 1)):
        asked = [golden for golden in goldens if id_ in graded[golden.name][0]]
        missed = [f"{golden.name} got {_given(graded[golden.name], id_)}, not {golden.settled[id_]}"
                  for golden in asked if graded[golden.name][1].get(id_) != golden.settled[id_]]
        if missed:
            found[id_] = "a golden was missed: " + "; ".join(missed)
        elif {golden.settled[id_] for golden in asked} != set(grading.ANSWERS):
            found[id_] = "no golden with a settled yes and one with a settled no was asked it"
        elif lone := [name for name in named
                      if not any(golden.pairs.get(name) in {g.name for g in asked} for golden in asked)]:
            found[id_] = f"no pair of goldens, with and without a sentence naming {', '.join(lone)}, was asked it"
        else:
            found[id_] = None
    return found


def _given(graded, id_):
    """What a golden's panel gave question `id_`: its settled answer, a flipped retry, or no answer."""
    _, answers, flipped = graded
    return answers.get(id_) or ("flipped retry" if id_ in flipped else "no answer")
