"""The task label of one skill on one host (doc 11, Rounds, results and labels), from its measures (`verdicts.summary`).

One rule: a label is decided by one function (`decide`) from the skill's measures and the named reasons its result is
in doubt, by the thresholds of 10 · Skills (`THRESHOLDS`).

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
- Each situation's floor (`floors`): every with-skill run of its cases must pass; one failed run makes it `too
  close`, a second makes it fail, and a situation with no case is missing (`missing`).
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

from rates import EPSILON, _round, as_runs, judge, mean, split
import arms

THRESHOLDS = {"task_pass_rate": 0.9, "max_gap": 0.10, "trigger_accuracy": 0.9, "min_runs": 3, "min_lift": 0.0,
              "format_conformance": 0.9, "headroom": 0.7}
UNSCORING = ("lift", "headroom")  # measures whose failure is not the skill's: never unsupported (`decide`)
THEIRS = "reference host: "  # a `split` key naming an arm of the reference host, not of the host judged
COMPARING = tuple(arm.name for arm in arms.TABLE if arm.compare not in (arms.BASE, arms.TESTED))  # `_compare`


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
    a team skill whose task cases ask no rule question, which has no lift to measure, and each case and arm with a
    run still unscored after its remake (`unknown`, doc 12, Remakes)."""
    least, pooled = thresholds["min_runs"], _pooled(false_done)
    undecided = [arm for arm in COMPARING if f"{arms.BY_NAME[arm].called}_pass_rate" in measures
                 and not measures.get("absent")  # no with-skill arm to compare: no comparison doubt
                 and any(not pooled[one]["decided"] for one in ("with_skill", arm))]
    return [f"{slot}: {count} scored run(s), {least} needed" for slot, count in sorted(measures["runs"].items())
            if count < least] + list(unsettled) + [
        f"false-done rate: no decided run in the with-skill or {_words(arm)}'s arm" for arm in undecided] + [
        f"{slot}: {n} of {m} scored run(s) settled on the rule questions" for slot, (n, m) in sorted(
            measures.get("rule_short", {}).items())] + [
        f"{slot}: {n} run(s) still unscored after the remake" for slot, n in sorted(
            measures.get("unknown", {}).items())] + [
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
    good = {one: {i: [[1, 1]] * (t["decided"] - t["false_done"]) + [[0, 1]] * t["false_done"] + [[None, 1]] * t.get(
                  "unknown", 0) for (i, a), t in (false_done or {}).items() if a == one}
            for one in ("with_skill", arm)}  # an unknown run: a false done at the skill's worst (`rates.mean`)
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
    close`, a second makes it fail (owner decision, 2026-11-20). A run still unscored after its remake keeps it `too
    close` too (doc 12, Remakes). `split` names its cases whose scored with-skill runs disagree (`situation_cases` of
    `summary`), where extra runs go: never a case only an unknown run holds, which extra runs cannot settle."""
    cases = as_runs({i: counts[:2] for i, counts in measures.get("situation_cases", {}).items()})
    return {f"situation {name}": {"verdict": ("pass", "too close")[bool(failed or unknown)] if failed < 2 else "fail",
                                  "failed": failed, "runs": tally["runs"], **({"unknown": unknown} if unknown else {}),
                                  "split": {"with_skill": split({i: cases[i] for i in group["cases"] if i in cases})}}
            for name, group in sorted(measures.get("situations", {}).items())
            if name != "none" and (tally := group.get("with_skill"))
            for failed, unknown in [(tally["runs"] - tally["passed"], tally.get("unknown", 0))]}


def _gap(name, verdict, measures, false_done, thresholds):
    """The named gap of a measure or floor that did not pass."""
    if name.startswith("situation "):
        return f"{name}: {verdict['failed']} of {verdict['runs']} with-skill runs failed" + (
            f", {verdict['unknown']} unscored after the remake" if verdict.get("unknown") else "") + (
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
