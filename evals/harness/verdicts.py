"""The task verdict of one skill on one host (doc 11, Rounds, results and labels): what each run scored, and the
rates and counts its label is decided from.

One rule: the measures of a skill are gathered by one function (`summary`) from its scored runs; its label is decided
from them by `decision.py`, where the harness code reads the label's names.

- A task run passes when every contract and rule expectation of its case passed, fails when one failed, and is not
  scored when one has no trusted answer and none failed (`task_outcome`). A check's verdict decides first; a grader's
  trusted answer decides what no check did, `yes` passing. Only those count (`rulequestions.py`): format ones are the
  skill's own format, which the without-skill arm cannot know, and the done question (`cases.done`) asks what the
  run says, not what it did.
- Pressure situations (doc 11): a case of a situation a plain agent cannot fail (`cases.SKILL_ONLY`) runs with the
  skill only and counts in no pass rate, lift or false-done rate. Each label gives every situation's pass and
  false-done counts per arm, and the cases with no situation apart (`situations`). Every with-skill run of a
  situation case must pass: one failed run makes that situation `too close`, a second makes it fail (`floors`); and
  the skill's cases must cover each situation `evals/situations.json` lists for it (`missing`).
- The task label never reads a trigger case: trigger accuracy is the trigger label's (`triggers.label`), a line of
  its own (doc 12, Proven use).
- The label reads the skill's kind (doc 12, Labels by kind). A team skill is scored by its lift over a plain agent
  on top of the floors. Lift and headroom read the rule-question pass rate alone (doc 12, Rule questions): a run's
  rule outcome counts only its rule expectations, and only cases with one count (`rules` of `summary`); every other
  measure reads every case. A team skill whose cases ask no rule question has no lift to measure (`doubts`); an
  internal skill ran no without-skill arm, so it has no lift and is scored by the floors.
  An internal skill's task case counts only with a contract expectation that one of harnesswright's own checks
  decides (`registry.own_checks`, doc 12, Worlds by kind); until each has one, the label is at most `inconclusive`.
  On each run, every one of those checks must decide, pass or fail; a run where one did not is a named doubt
  (`own_doubt`), as a grader's answer never stands in for an own check.

Standard library only.
"""

from cases import SKILL_ONLY
from handoffs import uncovered
from rates import _round, as_runs, mean
from decision import (  # noqa: F401  for the tests, which read the label's names here; code reads decision.py
    COMPARING, THEIRS, THRESHOLDS, UNSCORING, _compare, decide, doubts, floors, judged, missing)
import arms


SOURCES = ("contract", "rule")  # the sources a pass rate counts, each a dict source with that one key


def task_outcome(case, verdicts, answers, source=None):
    """(True, False or None, why) of one task run of `case`: `verdicts` are its check verdicts (one per expectation,
    None where it has no check), `answers` its trusted grader answers by question id (`q1` is the first). With
    `source`, one of `SOURCES`, only the expectations of that source count, for the label's pass rate by source."""
    counted = [number for number, e in enumerate(case.expectations, start=1) if isinstance(e["source"], dict)
               and (source is None or source in e["source"])]
    if not counted:
        return None, f"the case has no {source or 'contract or rule'} expectation"
    found = {}
    for number in counted:
        verdict = verdicts[number - 1]
        if verdict is not None and verdict["outcome"] in ("pass", "fail"):
            found[number] = verdict["outcome"] == "pass"
        elif f"q{number}" in answers:
            found[number] = answers[f"q{number}"] == "yes"
        else:
            found[number] = None
    failed = [n for n, passed in found.items() if passed is False]
    if failed:
        return False, f"expectation {failed[0]} failed"
    open_ = [n for n, passed in found.items() if passed is None]
    return (None, f"expectation {open_[0]} has no trusted answer") if open_ else (True, "")


def asks_rule(case):
    """Whether `case` asks a rule question: one of its expectations has a `rule` source (`rulequestions.expand`)."""
    return any(isinstance(e["source"], dict) and "rule" in e["source"] for e in case.expectations)


def own_checked(expectation, own_checks):
    """Whether `expectation` is a contract expectation that one of harnesswright's own checks decides
    (`registry.own_checks`): the one test both an internal case's configuration and each of its runs are held to."""
    return isinstance(expectation["source"], dict) and expectation.get("check", {}).get("name") in own_checks


def own_doubt(case, verdicts, own_checks):
    """Why one run of an internal skill's task `case` is in doubt, or None: a case with own-check expectations counts
    as checked on a run only when every one of those checks decided its expectation on that run, pass or fail
    (`verdicts`, the run's check verdicts). A grader's answer never stands in for an own check."""
    listed = [n for n, e in enumerate(case.expectations) if own_checked(e, own_checks)]
    if all((verdicts[n] or {}).get("outcome") in ("pass", "fail") for n in listed):  # none listed: `unchecked`
        return None
    return "no own check decided it on this run, and a grader's answer does not stand in for one"


def _counts(outcomes):
    """[passed, scored] of `outcomes` (True, False, or None for a run of unknown outcome), with [unknown] if any."""
    known = [o for o in outcomes if o is not None]
    return [sum(known), len(known)] + [len(outcomes) - len(known)] * (len(known) < len(outcomes))


def summary(cases, scored, compared=(), absent=False, situations=None, kind=None, own_checks=(), handoffs=None,
            rules=None):
    """The measures of one skill on one host: `cases` are its cases by id, `scored` the outcomes of its scored runs by
    (case id, arm), True or False, or None for a slot still unscored after its remake, a run of unknown outcome (doc 12,
    Remakes) that every rate sets by the arm's move and leaves out of the value as measured (`rates.mean`), that the
    floors read as `too close` (`decision.floors`), and that is a named doubt (`unknown`). `compared` are the comparison
    arms the round ran its task cases in too (`arms.compared`); each gives a pass rate named by its word (`Arm.called`),
    as `previous_pass_rate`. With `absent`, the skill has no folder yet and the round ran its task cases in no arm with
    it. `situations` is the manifest's record of the skill's situations (`rounds.plan`): a case a plain agent cannot
    fail (`SKILL_ONLY`) counts in no pass rate or lift, and each situation is reported apart. `kind` is the skill's
    declared kind (`registry.kinds`): an internal skill ran no without-skill arm, so it has no baseline and no lift, and
    each of its task cases with no contract expectation checked by one of `own_checks` (`registry.own_checks`) is named
    (`unchecked`). `handoffs` is the manifest's record of its hand-offs (`handoffs.record`): each listed pair with no
    sound or no faulty case is named (`handoffs_uncovered`). `rules` are the rule outcomes of the scored runs by (case
    id, arm), True or False, counting only rule expectations, for the cases with one: lift and headroom read them alone
    (`rule_per_case`). Trigger cases are the trigger label's (`triggers.label`), never the task label's."""
    situated = (situations or {}).get("cases", {})
    tasks = [i for i, case in cases.items() if case.kind == "task"]
    pooled = [i for i in tasks if situated.get(i) not in SKILL_ONLY]
    task_arms = (("without_skill",) if absent else ("with_skill",) + ("without_skill",) * (kind != "internal")) + (
        tuple(compared))  # a skill with no folder yet keeps its comparison arms, as its baseline label reports them
    arms_of = {i: ("with_skill",) if situated.get(i) in SKILL_ONLY else task_arms for i in tasks}
    counts = {(i, arm): _counts(scored.get((i, arm), [])) for i in tasks for arm in arms_of[i]}
    runs = {f"{i}, {arm}": counts[i, arm][1] for i in tasks for arm in arms_of[i]}
    unknown = {f"{i}, {arm}": counts[i, arm][2] for i in tasks for arm in arms_of[i] if counts[i, arm][2:]}
    per_case = {arm: {i: counts[i, arm] for i in pooled}
                for arm in task_arms}  # [passed, scored] runs of each case the rates pool, and [unknown] if any
    task_rate, baseline = (_round(mean(as_runs(per_case.get(arm, {})))) for arm in ("with_skill", "without_skill"))
    ruled, rules = [i for i in pooled if asks_rule(cases[i])], rules or {}  # the cases that ask a rule question
    rule_per_case = {arm: {i: _counts(rules.get((i, arm), [])) for i in ruled}
                     for arm in task_arms}  # [passed, scored] rule outcomes of each case lift and headroom read
    rule_short = {f"{i}, {arm}": [n, runs[f"{i}, {arm}"]] for i in ruled for arm in task_arms
                  if (n := _counts(rules.get((i, arm), []))[1]) < runs[f"{i}, {arm}"]}  # a scored run, no rule
    # outcome: its rule answer is not settled though a contract expectation failed, so the run is a doubt
    rule_rate, rule_base = (_round(mean(as_runs(rule_per_case.get(arm, {}))))
                            for arm in ("with_skill", "without_skill"))
    earlier = {f"{arms.BY_NAME[arm].called}_pass_rate": _round(mean(as_runs(per_case[arm])))
               for arm in compared if arm in per_case}
    earlier.update({"absent": True} if absent else {})
    groups = {}  # each situation's cases, and the cases with none apart, so earlier rounds stay comparable
    for i in tasks:
        groups.setdefault(situated.get(i) or "none", []).append(i)
    report = {}
    for name, ids in sorted(groups.items()):
        report[name] = {"cases": ids}
        for arm in arms_of[ids[0]]:  # a situation's cases share their arms
            passed, ran, *unsure = _counts([o for i in ids for o in scored.get((i, arm), [])])
            report[name][arm] = {"passed": passed, "runs": ran, **({"unknown": unsure[0]} if unsure else {})}
    listed = (situations or {}).get("listed")
    return {"kind": kind, "task_pass_rate": task_rate, "baseline_pass_rate": baseline, **earlier,
            "rule_pass_rate": rule_rate, "baseline_rule_pass_rate": rule_base,
            "lift": None if None in (rule_rate, rule_base) else round(rule_rate - rule_base, 4),
            "task_cases": len(pooled), "rule_cases": len(ruled), "rule_per_case": rule_per_case,
            "rule_short": rule_short, "runs": runs, "unknown": unknown,
            "per_case": per_case, "situations_listed": listed,
            "situation_cases": {i: counts.get((i, "with_skill"), [0, 0]) for i in tasks
                                if situated.get(i)},  # each floor's with-skill runs per case
            "unchecked": [i for i in tasks if kind == "internal" and not any(
                own_checked(e, own_checks) for e in cases[i].expectations)],
            "uncovered": sorted(set(listed or ()) - set(situated.values())),
            "handoffs_listed": (handoffs or {}).get("listed"), "handoffs_uncovered": uncovered(handoffs),
            "situations": report}
