"""The trigger cases of a label (doc 11, Rounds, results and labels): whether the skill loaded when it should.

One rule: a trigger run passes when the skill loaded exactly when its case says it should (`trigger_outcome`), and
a trigger case passes on half its scored runs (`passing`). The trigger label is a line of its own (`label`): the
task label never reads it, and a skill is shipped only when its task label is `verified` and its trigger label is
met (doc 12, Proven use).

- A load the host reported (`observed`) and one the adapter inferred from a read of the skill's `SKILL.md` both
  count, as the discovery probe counts them: some hosts, Codex among them, report no skill load of their own. The
  label names how many trigger runs rested on an inferred load only (`inferred_loads`).
- Only the with-skill arm of a trigger case is scored, as only it installs the skill. A trigger case passes when
  the skill loaded in at least half its scored runs if it should trigger, and in fewer than half if it should not.
- Trigger accuracy is that of the `test` split, the `train` split being for tuning a description. The trigger label
  is met when the skill has a test trigger case, each with at least `min_runs` scored runs, every planned trigger
  run was scored, and the accuracy reaches `trigger_accuracy` (10 · Skills); otherwise each gap is named.
- The label also lists each `train` trigger case that missed by the same rule (`misses`), with its loads, so a miss
  below the test line shows. A train miss never changes the trigger label: not its accuracy, gaps or `met`.

Standard library only.
"""

import arms
from verdicts import EPSILON


def trigger_outcome(case, log):
    """(passed, inferred) of one with-skill trigger run of `case`: whether the skill loaded exactly when it should,
    and whether only an inferred load says it loaded."""
    sources = {entry.get("source") for entry in log if entry.get("kind") == "skill" and entry.get("name") == case.skill}
    return bool(sources) == bool(case.should_trigger), bool(sources) and "observed" not in sources


def passing(cases, scored):
    """(ids, passed) of the test trigger cases among `cases` (by id): their ids, and whether each case with a scored
    with-skill run passed, from `scored`, the outcomes of the scored runs by (case id, arm)."""
    triggers = [i for i, case in cases.items() if case.kind == "trigger" and case.split == "test"]
    passed = [_passes(cases[i], scored[(i, arms.WITH)]) for i in triggers if scored.get((i, arms.WITH))]
    return triggers, passed


def misses(cases, scored):
    """Each `train` trigger case among `cases` (by id) whose scored with-skill runs, from `scored`, miss by the rule
    of `passing`, named with how many runs loaded the skill. A list only: no label reads it."""
    found = []
    for i, case in sorted(cases.items()):
        right = scored.get((i, arms.WITH), [])
        if case.kind == "trigger" and case.split == "train" and right and not _passes(case, right):
            loads = sum(right) if case.should_trigger else len(right) - sum(right)
            found.append(f"{i}: loaded in {loads} of {len(right)} run(s), should{'' if case.should_trigger else ' not'}"
                         " trigger")
    return found


def _passes(case, right):
    """Whether a trigger case passes on `right`, each scored run's outcome (did it do what the case says): the skill
    loaded in at least half the runs of a should-trigger case, in fewer than half of a should-not."""
    return 2 * sum(right) >= len(right) if case.should_trigger else 2 * sum(right) > len(right)


def label(cases, scored, unsettled, inferred, thresholds):
    """The trigger label of one skill on one host: `cases` its cases by id, `scored` the outcomes of its scored runs by
    (case id, arm), `unsettled` the named trigger runs not scored, `inferred` how many scored ones rest on an inferred
    load only, and `thresholds` the label's (`verdicts.THRESHOLDS`)."""
    ids, passed = passing(cases, scored)
    runs = {f"{i}, {arms.WITH}": len(scored.get((i, arms.WITH), [])) for i in ids}
    accuracy = round(sum(passed) / len(passed), 4) if passed else None
    least, floor = thresholds["min_runs"], thresholds["trigger_accuracy"]
    gaps = ["test trigger cases: none"] * (not ids) + [
        f"{slot}: {count} scored run(s), {least} needed" for slot, count in sorted(runs.items()) if count < least]
    gaps += list(unsettled)
    if accuracy is not None and accuracy < floor - EPSILON:
        gaps.append(f"trigger accuracy {accuracy:.0%} below {floor:.0%}")
    return {"accuracy": accuracy, "threshold": floor, "cases": len(ids), "runs": runs, "inferred_loads": inferred,
            "met": not gaps, "gaps": gaps, "train_misses": misses(cases, scored)}
