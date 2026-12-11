"""Rates, and the one rule that decides every measure of a label (doc 12, Verdicts).

A rate is the mean of per-case rates, so extra runs on some cases weigh them no more (`mean`). A split case is one
whose runs disagree, or that holds a run of unknown outcome (`split`): a slot still unscored after its remake
(doc 12, Remakes), written `[None, asked]`. An unknown run is left out of the value as measured, and set at a
measure's best and worst by the arm's own move before the split flip: passed where its arm moves up, failed where
it moves down. As a comparison arm moves against the skill, that sets it against the skill at the worst and for it
at the best in every arm. A measure is decided `pass`, `fail` or `too close` by one function (`judge`): it fails
when it fails even at its best for the skill, passes when it passes even at its worst, and is `too close` otherwise.
`decision.py` applies it to each measure. Standard library only.
"""

EPSILON = 1e-9


def as_runs(per_case):
    """{case: [[passed, asked]] per run} of `per_case` ({case: [passed, scored]} or [passed, scored, unknown] runs):
    each run passed or failed, and each unknown one `[None, 1]`."""
    return {i: [[1, 1]] * counts[0] + [[0, 1]] * (counts[1] - counts[0]) + [[None, 1]] * (counts[2:] or [0])[0]
            for i, counts in per_case.items()}


def _set(runs, move):
    """`runs` with each unknown run set by `move`: left out at 0, passed whole at 1, failed whole at -1."""
    return [run if run[0] is not None else [run[1] * (move > 0), run[1]] for run in runs
            if run[0] is not None or move]


def mean(cases, move=0, by_items=False):
    """The mean of per-case rates of `cases` ({case: [[passed, asked] of each run]}), each case's rate its passed items
    over its asked items; None with no case. Unknown runs are set first (`_set`). A split case is one whose runs
    disagree. At its best (`move` 1) one run of each split case, its worst, passes whole; at its worst (`move` -1) one,
    its best, fails whole: a run for a pass rate, the items of one run for format conformance. Unsplit cases never move.
    With `by_items`, each case weighs as many as its items per run (format conformance: doc 10 counts the skill's format
    expectations), so a clean round gives the pooled items' share, and extra runs on one case weigh it no more."""
    rates, weights = [], []
    for runs in cases.values():
        runs = _set([run for run in runs if run[1]], move)
        if not runs:
            continue
        passed, asked = sum(run[0] for run in runs), sum(run[1] for run in runs)
        if move and len({run[0] / run[1] for run in runs}) > 1:
            moved = (min if move > 0 else max)(runs, key=lambda run: run[0] / run[1])
            passed += moved[1] - moved[0] if move > 0 else -moved[0]
        rates.append(passed / asked)
        weights.append(sum(run[1] for run in runs) / len(runs) if by_items else 1)
    return sum(w * rate for w, rate in zip(weights, rates)) / sum(weights) if rates else None


def split(cases):
    """The ids of the split cases of `cases` (as `mean` reads them): those whose scored runs disagree, or that hold an
    unknown run, which extra runs can settle as they settle a split (doc 12, Remakes)."""
    return sorted(i for i, runs in cases.items() if any(run[0] is None for run in runs if run[1])
                  or len({run[0] / run[1] for run in runs if run[1]}) > 1)


def _round(value):
    return None if value is None else round(value, 4)


def judge(at, meets, reads):
    """The verdict of one measure (doc 12, Verdicts), the one rule for every measure: {"verdict", "value", "best",
    "worst", "split"}, where `at(move)` is the measure as measured (0), at its best for the skill (1) and at its worst
    (-1), and `meets(value)` says whether a value passes. It fails when it fails even at its best, passes when it
    passes even at its worst, and is `too close` otherwise. `split` names the split cases of each arm it `reads`
    ({arm: cases}), where extra runs go (`extras.wanted`). None when the measure has no value."""
    value, best, worst = at(0), at(1), at(-1)
    if None in (value, best, worst):
        return None
    verdict = "fail" if not meets(best) else "pass" if meets(worst) else "too close"
    return {"verdict": verdict, "value": _round(value), "best": _round(best), "worst": _round(worst),
            "split": {arm: split(cases) for arm, cases in sorted(reads.items())}}
