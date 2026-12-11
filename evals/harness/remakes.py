"""Remakes in the round (doc 12, Remakes): which slots an attempt owes a remake, the gate that marks them, and
which attempt is the round's result.

One rule: a remake happens only in a new attempt, which the round starts by itself (`gates.run`) when the last gate,
`remakes`, returns any slot. Every gate runs again in that attempt, so each list it makes holds one entry per slot.
A slot gets at most one remake, whatever unscored its first try (`runs.TRIES`):

- a slot whose run is `void` for the first time, which `runs.run` remakes as it does today;
- a kept or made task run whose own page is not settled: its outcome is None (`verdicts.task_outcome`), and each
  counted expectation left open has no answer on its page and is not `untrusted` in its grade record. A question
  its goldens untrust unscores every run alike and never makes a slot owed. The gate marks such a slot
  (`runs.UNSETTLED`), and `runs.run` sets its first try aside before it makes the remake.

`remade` says, from a slot's own records, whether its one remake is spent and why; the label lists those slots and
counts a task slot still unscored after its remake as a run of unknown outcome (`labels._unknown`).

Standard library only.
"""

import json
from pathlib import Path

import endings
import labels
import runs
import verdicts

GATE = "remakes"


def owed(folder, attempt, cases, gates):
    """[(the run entry, why)] of each slot that attempt `attempt` of the round in `folder` owes a remake, from its
    gates by name: the runs as `labels.with_extras` lists them, so extra runs count too. `cases` are the round's
    cases by (skill, case id)."""
    found = []
    for made in labels.with_extras(gates)["run"]["outcome"]:
        path = Path(folder) / "runs" / made["key"]
        if _tries(path):  # remade once already, for any reason: never owed again
            continue
        if made["status"] == "void" and len(runs.stored(path)[1]) == 1:
            found.append((made, "void: " + runs.stored(path)[1][0]))
            continue
        case = cases[(made["skill"], made["case"])]
        if made["status"] in ("kept", "made") and case.kind == "task":
            why = _unsettled(path, Path(folder) / "grades" / attempt / "runs" / f"{made['key']}.json", case)
            if why:
                found.append((made, why))
    return found


def remade(path):
    """[(kind, why)] of each try of the slot at `path` that no reader scores, when the slot was remade: it holds such
    a try and one more try besides. [] for a slot never remade. Read from the slot's records alone: each void's and
    each try not loaded's reason, and a first try set aside for its own page once its bundle is aside
    (`unsettled/0/`), never from the marker alone. The label lists these (doc 12, Remakes)."""
    path = Path(path)
    unscored = [("void", why) for why in runs._reasons(path / runs.VOID)] + [
        ("not loaded", why) for why in runs._reasons(path / runs.UNLOADED)] + [
        ("unsettled", why) for why in runs._reasons(path / runs.UNSETTLED)[:1]
        if (path / runs.UNSETTLED_RUNS / "0" / runs.BUNDLE).is_dir()]
    return unscored if len(unscored) + (path / runs.BUNDLE).is_dir() >= runs.TRIES else []


def _tries(path):
    """How many tries of the slot at `path` were set aside or not loaded: each one used up its one remake. A void
    counts here only once it has been remade, which `owed` reads from the slot's status."""
    found = runs.stored(path)
    remade_void = found is not None and found[0] == "kept" and (path / runs.VOID).is_file()
    return runs.unsettled(path) + runs.misses(path) + remade_void


def _unsettled(path, graded, case):
    """Why the run at `path` is owed a remake for its own page, or "": its outcome is None and each counted
    expectation left open has no answer and is not untrusted in its grade record (`graded`)."""
    checked = json.loads((path / "checks.json").read_text())["verdicts"]
    record = json.loads(graded.read_text()) if graded.is_file() else {"answers": {}, "untrusted": {}}
    if verdicts.task_outcome(case, checked, record["answers"])[0] is not None:
        return ""
    open_ = [f"q{n}" for n, e in enumerate(case.expectations, start=1) if isinstance(e["source"], dict)
             and not (checked[n - 1] is not None and checked[n - 1]["outcome"] in ("pass", "fail"))
             and f"q{n}" not in record["answers"]]
    if not open_ or any(question in record["untrusted"] for question in open_):
        return ""
    return "its own page left " + ", ".join(open_) + " unanswered"


def remakes_gate(r):
    """The remakes gate of the round `r` (`gates.Round`), last in `gates.GATES`: mark each owed slot whose page is
    not settled (`runs.UNSETTLED`) and return every owed slot, which the next attempt remakes. No run changes."""
    gates = {g["gate"]: g for g in json.loads((r.folder / "attempts" / f"{r.attempt}.json").read_text())["gates"]}
    found = []
    for made, why in owed(r.folder, r.attempt, r.cases, gates):
        if made["status"] != "void":
            runs.mark_unsettled(r.folder / "runs" / made["key"], why)
        found.append({"key": made["key"], "skill": made["skill"], "case": made["case"], "arm": made["arm"],
                      "host": made["host"], "number": made["number"], "why": why})
    return found


def owing(attempt):
    """The slots attempt record `attempt` left owed: what its remakes gate returned, or [] without one."""
    return next((g.get("outcome") or [] for g in attempt.get("gates") or [] if g.get("gate") == GATE), [])


def final(attempt, name):
    """Whether attempt record `attempt`, named `name`, is the round's result: it says it ran its whole gate list
    (`endings.ended`), a passed label gate is in it, and its remakes gate, where it had one, returned no slot. A
    relabel attempt and a round labelled before remakes existed have no remakes gate; a trial has no label gate."""
    gates = attempt.get("gates") or []
    return (endings.ended(attempt, name) == endings.PASSED
            and any(g.get("gate") == "label" and g.get("passed") for g in gates)
            and all(g.get("passed") for g in gates) and not owing(attempt))
