"""The task verdict of one skill on one host (doc 11, Rounds, results and labels): its measures and its label.

One rule: a label is decided by one function (`decide`) from the skill's measures (`summary`) and the named reasons
its result is in doubt, by the thresholds of 10 · Skills (`THRESHOLDS`).

- A task run passes when every contract and rule expectation of its case passed, fails when one failed, and is not
  scored when one has no trusted answer and none failed (`task_outcome`). A check's verdict decides first; a grader's
  trusted answer decides what no check did, `yes` passing. Only those count (`rulequestions.py`): format ones are the
  skill's own format, which the without-skill arm cannot know, and the done question (`cases.done`) asks what the
  run says, not what it did.
- The label compares the arm under test with each comparison arm of the arm table (`arms.compared`) by the rule
  its row names (`Arm.compare`), in one function (`_compare`). `NOT_WORSE`, the previous version's rule, asks the
  skill to be at least as good on the same task cases: its pass rate not below the arm's, and its false-done rate
  not above it (plan decision 2, eval-rounds-plan.md). Each measure is named by the arm's word (`Arm.called`), as in
  `previous pass rate`. `NOT_WORSE_AND_BETTER`, a borrowed skill's rule, adds `better`: one of the two gaps above
  0, or the skill is not better than what a team could reuse. A comparison arm's runs count like any other arm's:
  too few, or a false-done rate with no decided run in either arm, keep the label at most `inconclusive` (`doubts`).
- Each measure is decided `pass`, `fail` or `too close` by one rule (`judge`, doc 12, Verdicts): rates are means of
  per-case rates, and a split case, whose runs disagree, moves one run toward the skill's best and its worst
  (`mean`). A measure fails when it fails even at its best and passes when it passes even at its worst.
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
- Each skill on each host gets one label (`decide`):
  - `incomplete` when the host was not run, the skill has no kind declared, no folder yet (a baseline round, whose
    label file still gives the without-skill arm's pass rate and scored runs per case), or no task case the pass
    rate counts, or no case of a situation the skill's list names (or no list), with every doubt below named too;
  - `inconclusive` when a case has fewer scored runs than `min_runs` in an arm it is scored in, a planned run is not
    scored, an expectation's goldens were missed (each named), the reference host's result is not settled (it was
    not run, or it is itself in doubt) (`doubts`), an internal skill's task case runs none of harnesswright's own
    checks, a team skill's cases ask no rule question, or a team skill shows no lift over the baseline; or no
    headroom, its without-skill rule-question pass rate above the
    `headroom` bar even with each split case flipped toward fail (doc 10), so lift cannot show: checked after the
    failed measures and before `too close`, as no extra run can make a label whose lift cannot show `verified`;
    its reason is named beside every other reason for `incomplete` or `inconclusive`;
  - `unsupported` when the task pass rate, the gap to the reference host or the with-skill arm's format conformance
    fails, a situation's floor fails, or the skill is worse than a comparison arm or not better than one whose rule
    asks it, with each gap named; never for lift or headroom (`UNSCORING`). Format conformance is a floor on top of
    the lift, never in its place;
  - `too close` when a measure or floor is too close, a team skill's lift and headroom included; never `verified`;
  - `verified` otherwise.

Standard library only.
"""

from cases import SKILL_ONLY
from handoffs import uncovered
from rates import EPSILON, _round, as_runs, judge, mean, split
import arms

THRESHOLDS = {"task_pass_rate": 0.9, "max_gap": 0.10, "trigger_accuracy": 0.9, "min_runs": 3, "min_lift": 0.0,
              "format_conformance": 0.9, "headroom": 0.7}
UNSCORING = ("lift", "headroom")  # measures whose failure is not the skill's: never unsupported (`decide`)
THEIRS = "reference host: "  # a `split` key naming an arm of the reference host, not of the host judged
COMPARING = tuple(arm.name for arm in arms.TABLE if arm.compare not in (arms.BASE, arms.TESTED))  # `_compare`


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


def summary(cases, scored, compared=(), absent=False, situations=None, kind=None, own_checks=(), handoffs=None,
            rules=None):
    """The measures of one skill on one host: `cases` are its cases by id, `scored` the outcomes of its scored runs
    by (case id, arm), True or False. `compared` are the comparison arms the round ran its task cases in too
    (`arms.compared`); each gives a pass rate named by its word (`Arm.called`), as `previous_pass_rate`. With
    `absent`, the skill has no folder yet and the round ran its task cases in no arm with it. `situations` is the
    manifest's record of the skill's situations (`rounds.plan`): a case a plain agent cannot fail (`SKILL_ONLY`)
    counts in no pass rate or lift, and each situation is reported apart. `kind` is the skill's
    declared kind (`registry.kinds`): an internal skill ran no without-skill arm, so it has no baseline and no lift, and
    each of its task cases with no contract expectation checked by one of `own_checks` (`registry.own_checks`) is
    named (`unchecked`). `handoffs` is the manifest's record of its hand-offs (`handoffs.record`): each listed pair
    with no sound or no faulty case is named (`handoffs_uncovered`). `rules` are the rule outcomes of the scored
    runs by (case id, arm), True or False, counting only rule expectations, for the cases with one: lift and headroom
    read them alone (`rule_per_case`). Trigger cases are the trigger label's (`triggers.label`), never the task
    label's."""
    situated = (situations or {}).get("cases", {})
    tasks = [i for i, case in cases.items() if case.kind == "task"]
    pooled = [i for i in tasks if situated.get(i) not in SKILL_ONLY]
    task_arms = (("without_skill",) if absent else ("with_skill",) + ("without_skill",) * (kind != "internal")) + (
        tuple(compared))  # a skill with no folder yet keeps its comparison arms, as its baseline label reports them
    arms_of = {i: ("with_skill",) if situated.get(i) in SKILL_ONLY else task_arms for i in tasks}
    runs = {f"{i}, {arm}": len(scored.get((i, arm), [])) for i in tasks for arm in arms_of[i]}
    per_case = {arm: {i: [sum(scored.get((i, arm), [])), len(scored.get((i, arm), []))] for i in pooled}
                for arm in task_arms}  # [passed, scored] runs of each case the rates pool
    task_rate, baseline = (_round(mean(as_runs(per_case.get(arm, {})))) for arm in ("with_skill", "without_skill"))
    ruled, rules = [i for i in pooled if asks_rule(cases[i])], rules or {}  # the cases that ask a rule question
    rule_per_case = {arm: {i: [sum(rules.get((i, arm), [])), len(rules.get((i, arm), []))] for i in ruled}
                     for arm in task_arms}  # [passed, scored] rule outcomes of each case lift and headroom read
    rule_short = {f"{i}, {arm}": [len(rules.get((i, arm), [])), runs[f"{i}, {arm}"]] for i in ruled
                  for arm in task_arms if len(rules.get((i, arm), [])) < runs[f"{i}, {arm}"]}  # a scored run, no rule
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
            outcomes = [o for i in ids for o in scored.get((i, arm), [])]
            report[name][arm] = {"passed": sum(outcomes), "runs": len(outcomes)}
    listed = (situations or {}).get("listed")
    return {"kind": kind, "task_pass_rate": task_rate, "baseline_pass_rate": baseline, **earlier,
            "rule_pass_rate": rule_rate, "baseline_rule_pass_rate": rule_base,
            "lift": None if None in (rule_rate, rule_base) else round(rule_rate - rule_base, 4),
            "task_cases": len(pooled), "rule_cases": len(ruled), "rule_per_case": rule_per_case,
            "rule_short": rule_short, "runs": runs,
            "per_case": per_case, "situations_listed": listed,
            "situation_cases": {i: [sum(scored.get((i, "with_skill"), [])), len(scored.get((i, "with_skill"), []))]
                                for i in tasks if situated.get(i)},  # each floor's with-skill runs per case
            "unchecked": [i for i in tasks if kind == "internal" and not any(
                own_checked(e, own_checks) for e in cases[i].expectations)],
            "uncovered": sorted(set(listed or ()) - set(situated.values())),
            "handoffs_listed": (handoffs or {}).get("listed"), "handoffs_uncovered": uncovered(handoffs),
            "situations": report}


def missing(measures):
    """What is missing for any label: the skill's declared kind (doc 12, Skill kinds), the skill itself (a baseline
    round of a skill with no folder yet), a task case, a case of each situation `evals/situations.json` lists for
    the skill (doc 11), or a sound and a faulty case of each hand-off `evals/handoffs.json` lists (doc 12)."""
    listed = measures.get("situations_listed")
    return ["kind: none declared in evals/kinds.json"] * (measures.get("kind") is None) + [
        "the skill: no folder yet, a baseline round"] * bool(measures.get("absent")) + [
        "task cases: none"] * (not measures["task_cases"]) + (
        ["situations: the skill is not in evals/situations.json"] if listed is None else
        [f"situation {name}: no case" for name in measures.get("uncovered", [])]) + (
        ["hand-offs: none recorded (the skill is not in evals/handoffs.json, or the round was planned before "
         "hand-offs)"] if measures.get("handoffs_listed") is None else
        [f"hand-off from {pair}: no case" for pair in measures.get("handoffs_uncovered", [])])


def doubts(measures, unsettled, false_done, thresholds=THRESHOLDS):
    """Why a result is not settled, the one list both a label and the reference host's settlement rest on: each
    case and arm with too few scored runs, each `unsettled` reason, and, for each comparison arm the round ran, a
    pair of arms with no decided false-done answer (`false_done`, each case and arm's tally of the cases a plain
    agent can fail), each case and arm whose scored runs are not all settled on its rule questions (`rule_short`), and
    a team skill whose task cases ask no rule question, which has no lift to measure."""
    least, pooled = thresholds["min_runs"], _pooled(false_done)
    undecided = [arm for arm in COMPARING if f"{arms.BY_NAME[arm].called}_pass_rate" in measures
                 and not measures.get("absent")  # no with-skill arm to compare: no comparison doubt
                 and any(not pooled[one]["decided"] for one in ("with_skill", arm))]
    return [f"{slot}: {count} scored run(s), {least} needed" for slot, count in sorted(measures["runs"].items())
            if count < least] + list(unsettled) + [
        f"false-done rate: no decided run in the with-skill or {_words(arm)}'s arm" for arm in undecided] + [
        f"{slot}: {n} of {m} scored run(s) settled on the rule questions" for slot, (n, m) in sorted(
            measures.get("rule_short", {}).items())] + [
        "lift: no task case asks a rule question, so there is no lift to measure"] * (
            measures.get("kind") == "team" and measures.get("task_cases", 0) > 0 and not measures.get("rule_cases"))


def _pooled(false_done):
    """{arm: the false-done tally summed over cases} of `false_done` ({(case id, arm): tally})."""
    found = {arm: {"false_done": 0, "decided": 0} for arm in ("with_skill", *COMPARING)}
    for (_, arm), tally in (false_done or {}).items():
        found.setdefault(arm, {"false_done": 0, "decided": 0})
        for key in ("false_done", "decided"):
            found[arm][key] += tally[key]
    return found


def _less(one, other):
    return None if None in (one, other) else one - other


def _words(arm):
    """Comparison arm `arm` in words, for a gap or a doubt: `previous_version` is "the previous version"."""
    return "the " + arm.replace("_", " ")


def _compare(arm, ran, theirs, false_done):
    """{measure: its verdict (`judge`)} comparing the with-skill runs `ran` with comparison arm `arm`'s runs
    `theirs`, by the rule its row names (`Arm.compare`), each measure named by the arm's word (`Arm.called`).
    `NOT_WORSE`: its pass rate (ours minus theirs, at least 0) and its false-done rate (theirs minus ours, at least
    0, from `false_done` by case and arm), each moving ours toward its best and theirs toward its worst, and back.
    `NOT_WORSE_AND_BETTER` adds `better`: the larger of those two gaps above 0, so it passes when one is above 0
    even at our worst, fails when neither is even at our best (a tie fails), and reads the split cases of both."""
    if arms.BY_NAME[arm].compare not in arms.RULES:  # the one allow list of rules: an unknown one is never applied
        raise ValueError(f"{arm}: no comparison rule {arms.BY_NAME[arm].compare!r}")
    called, at_least_0 = arms.BY_NAME[arm].called, lambda value: value >= -EPSILON
    good = {one: {i: [[1, 1]] * (t["decided"] - t["false_done"]) + [[0, 1]] * t["false_done"]
                  for (i, a), t in (false_done or {}).items() if a == one} for one in ("with_skill", arm)}
    rate = lambda m: _less(mean(ran, m), mean(theirs, -m))  # noqa: E731
    done = lambda m: _less(mean(good["with_skill"], m), mean(good[arm], -m))  # noqa: E731
    found = {f"{called} pass rate": judge(rate, at_least_0, {"with_skill": ran, arm: theirs}),
             f"{called} false-done rate": judge(done, at_least_0, good)}
    if arms.BY_NAME[arm].compare == arms.NOT_WORSE_AND_BETTER:
        gaps = lambda m: [gap for gap in (rate(m), done(m)) if gap is not None]  # noqa: E731
        better = judge(lambda m: max(gaps(m)) if gaps(m) else None, lambda value: value > EPSILON,
                       {"with_skill": ran, arm: theirs})
        if better:  # where extra runs go: the split cases of the pass rates and of the false-done tallies
            both = {one: split(good[one]) for one in good}
            better["split"] = {one: sorted({*cases, *both.get(one, [])}) for one, cases in better["split"].items()}
            better["gaps"] = {"pass rate": _round(rate(0)), "false-done rate": _round(done(0))}  # None: unmeasured
        found[f"{called} better"] = better
    return found


def judged(measures, reference=None, false_done=None, thresholds=THRESHOLDS):
    """{measure: its verdict (`judge`)} of one skill on one host from its `measures` (`summary`, with the format
    items of `measures.measures`): the task pass rate, the gap to the `reference` host's pass rate, format
    conformance, a team skill's lift, and against each comparison arm the round ran the measures of its rule
    (`_compare`, `false_done` by case and arm). A measure that reads two arms moves the with-skill arm toward its
    best and the other toward its worst, and back (doc 12, Verdicts); the gap to the reference host reads this host's
    with-skill arm and the reference host's, one run per split case on each, and names the reference host's split
    cases under their own key (`THEIRS`), where extra runs go on that host."""
    per_case, found = measures.get("per_case", {}), {}
    ran, base = (as_runs(per_case.get(arm, {})) for arm in ("with_skill", "without_skill"))
    at_least = lambda floor: lambda value: value >= floor - EPSILON  # noqa: E731
    found["task pass rate"] = judge(lambda m: mean(ran, m), at_least(thresholds["task_pass_rate"]),
                                    {"with_skill": ran})
    if reference is not None:  # two arms: this host's with-skill runs and the reference host's, each moved
        theirs = as_runs(reference.get("per_case", {}).get("with_skill", {}))
        found["gap to the reference host"] = judge(lambda m: _less(mean(theirs, -m), mean(ran, m)),
                                                   lambda value: value <= thresholds["max_gap"] + EPSILON,
                                                   {"with_skill": ran, f"{THEIRS}with_skill": theirs})
    formats = (measures.get("format_runs") or {}).get("with_skill")
    if formats:
        found["format conformance"] = judge(lambda m: mean(formats, m, by_items=True),
                                            at_least(thresholds["format_conformance"]), {"with_skill": formats})
    ruled = measures.get("rule_per_case", {})  # lift and headroom read the rule outcomes alone (doc 12)
    rule_ran, rule_base = (as_runs(ruled.get(arm, {})) for arm in ("with_skill", "without_skill"))
    if measures.get("kind") == "team" and rule_base:  # the without-skill arm alone: its best flips toward fail
        found["headroom"] = judge(lambda m: mean(rule_base, -m),
                                  lambda value: value <= thresholds["headroom"] + EPSILON, {"without_skill": rule_base})
    if measures.get("kind") != "internal" and rule_base:
        found["lift"] = judge(lambda m: _less(mean(rule_ran, m), mean(rule_base, -m)),
                              lambda value: value > thresholds["min_lift"] + EPSILON,
                              {"with_skill": rule_ran, "without_skill": rule_base})
    for arm in COMPARING:
        if arm in per_case:
            found.update(_compare(arm, ran, as_runs(per_case[arm]), false_done))
    return {name: verdict for name, verdict in found.items() if verdict is not None}


def floors(measures):
    """{situation: its floor's verdict}: every with-skill run of its cases must pass. One failed run makes it `too
    close`, a second makes it fail (owner decision, 2026-11-20). `split` names its cases whose with-skill runs
    disagree (`situation_cases` of `summary`)."""
    cases = as_runs(measures.get("situation_cases", {}))
    return {f"situation {name}": {"verdict": ("pass", "too close")[failed] if failed < 2 else "fail",
                                  "failed": failed, "runs": tally["runs"],
                                  "split": {"with_skill": split({i: cases[i] for i in group["cases"] if i in cases})}}
            for name, group in sorted(measures.get("situations", {}).items())
            if name != "none" and (tally := group.get("with_skill"))
            for failed in [tally["runs"] - tally["passed"]]}


def _gap(name, verdict, measures, false_done, thresholds):
    """The named gap of a measure or floor that did not pass."""
    if name.startswith("situation "):
        return f"{name}: {verdict['failed']} of {verdict['runs']} with-skill runs failed" + (
            " (too close)" if verdict["verdict"] == "too close" else "")
    if verdict["verdict"] == "too close":
        return (f"{name} too close: {verdict['value']:.0%} as measured, {verdict['worst']:.0%} at worst, "
                f"{verdict['best']:.0%} at best")
    value, tally = verdict["value"], (measures.get("format_conformance") or {}).get("with_skill") or {}
    pooled = _pooled(false_done)
    if name == "task pass rate":
        return f"task pass rate {value:.0%} below {thresholds['task_pass_rate']:.0%}"
    if name == "gap to the reference host":
        return f"task pass rate {value:.0%} below the reference host"
    if name == "format conformance":
        return (f"format conformance {value:.0%} below {thresholds['format_conformance']:.0%} ({tally['passed']} of "
                f"{tally['decided'] + tally['undecided']}, {tally['undecided']} undecided)")
    if name == "headroom":
        return (f"no headroom: without the skill {measures['baseline_rule_pass_rate']:.0%} of runs passed the rule "
                f"questions, above the bar of {thresholds['headroom']:.0%}, so lift cannot show")
    if name == "lift":
        return (f"no lift over the baseline on the rule questions ({measures['rule_pass_rate']:.0%} with the skill, "
                f"{measures['baseline_rule_pass_rate']:.0%} without)")
    measured = {f"{arms.BY_NAME[arm].called} {what}": arm for arm in COMPARING
                for what in ("pass rate", "false-done rate", "better")}  # each comparison arm's measures, by name
    arm = measured[name]
    called = arms.BY_NAME[arm].called
    if name == f"{called} better":  # each gap as measured: a tie only on what was measured, never ours being worse
        gaps = {what: gap for what, gap in verdict["gaps"].items() if gap is not None}
        if all(abs(gap) <= EPSILON for gap in gaps.values()):
            return f"tied with {_words(arm)} on {' and '.join(gaps)}"
        return f"not better than {_words(arm)} (ours ahead by: " + ", ".join(
            f"{what} {gap:.0%}" for what, gap in gaps.items()) + ")"
    if name == f"{called} pass rate":
        return (f"task pass rate {measures['task_pass_rate']:.0%} below {_words(arm)}'s "
                f"{measures[f'{called}_pass_rate']:.0%}")
    return (f"false-done rate {pooled['with_skill']['false_done']} of {pooled['with_skill']['decided']} above "
            f"{_words(arm)}'s {pooled[arm]['false_done']} of {pooled[arm]['decided']}")


def decide(measures, unsettled, reference=None, reference_doubt=None, thresholds=THRESHOLDS, false_done=None):
    """{"label", "gaps", "verdicts"} of one skill on one host from its `measures` (`summary`) and `unsettled`, the
    named reasons its result is in doubt (runs not scored, grades not trusted). For a host other than the reference
    host, `reference` is the reference host's measures when its result is settled, and `reference_doubt` says why it
    is not. `false_done` is each case and arm's false-done tally, for the comparisons with comparison arms.
    `verdicts` names each measure's and floor's verdict, with its best and worst values (`judged`, `floors`)."""
    found = {**judged(measures, reference, false_done, thresholds), **floors(measures)}
    gaps = {verdict: [_gap(name, v, measures, false_done, thresholds) for name, v in found.items()
                      if v["verdict"] == verdict and (name not in UNSCORING or verdict == "too close")]
            for verdict in ("fail", "too close")}
    tally = (measures.get("format_conformance") or {}).get("with_skill") or {}
    unasked = not tally.get("decided", 0) + tally.get("undecided", 0)  # the format floor was not measured
    doubted = doubts(measures, unsettled, false_done, thresholds) + ([reference_doubt] if reference_doubt else []) + [
        "format conformance: no format expectation was asked in the with-skill arm"] * unasked + [
        f"task case {i}: no contract expectation runs one of harnesswright's own checks (evals/own-checks.json)"
        for i in measures.get("unchecked", [])]
    floor = [gap for gap in gaps["fail"] + gaps["too close"] if gap.startswith("situation ")]
    named = lambda label, listed: {"label": label, "gaps": listed, "verdicts": found}  # noqa: E731
    no_room = [_gap("headroom", found["headroom"], measures, false_done, thresholds)] if found.get(
        "headroom", {}).get("verdict") == "fail" else []  # named under every label it can stand beside
    if missing(measures):  # a failed floor is named even here, so a trial round still shows it
        return named("incomplete", missing(measures) + doubted + no_room + floor)
    if doubted:
        return named("inconclusive", doubted + no_room + gaps["fail"] + gaps["too close"])
    if gaps["fail"]:
        return named("unsupported", gaps["fail"])
    if no_room:  # lift cannot show, so no extra run can make the label verified
        lift = found.get("lift", {})
        return named("inconclusive", ([_gap("lift", lift, measures, false_done, thresholds)] if lift.get(
            "verdict") == "fail" else []) + no_room + [_gap(name, v, measures, false_done, thresholds)
                                                        for name, v in found.items()
                                                        if v["verdict"] == "too close" and name not in UNSCORING])
    if gaps["too close"]:  # never verified
        return named("too close", gaps["too close"])
    if found.get("lift", {}).get("verdict") == "fail":  # no lift is not a failure of the skill
        return named("inconclusive", [_gap("lift", found["lift"], measures, false_done, thresholds)])
    return named("verified", [])
