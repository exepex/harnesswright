"""Runs of unknown outcome (doc 12, Remakes): a slot still unscored after its remake stays in the decision, set
against the skill at the worst and for it at the best by its arm's part in the measure, left out of the value as
measured, split for extra runs, `too close` on a floor, a false done at the worst, and a named doubt."""

import unittest

from test_labels import case
from test_verdicts import formatted, summary

import arms
import decision
import rates


class Rates(unittest.TestCase):
    def test_an_unknown_run_is_left_out_as_measured_passed_at_best_failed_at_worst_then_the_split_flips(self):
        runs = {"a": [[1, 1], [1, 1], [None, 1]]}
        self.assertEqual(rates.mean(runs), 1.0)  # left out
        self.assertEqual(rates.mean(runs, 1), 1.0)  # passed: no run disagrees, nothing flips
        self.assertAlmostEqual(rates.mean(runs, -1), 1 / 3)  # failed, then the split case flips one more run
        self.assertEqual(rates.split(runs), ["a"])  # split for extra runs even where every scored run agrees
        self.assertEqual(rates.as_runs({"a": [2, 2, 1], "b": [1, 2]}),
                         {"a": [[1, 1], [1, 1], [None, 1]], "b": [[1, 1], [0, 1]]})

    def test_a_case_whose_only_run_is_unknown_has_no_rate_as_measured(self):
        self.assertIsNone(rates.mean({"a": [[None, 1]]}))
        self.assertEqual((rates.mean({"a": [[None, 1]]}, 1), rates.mean({"a": [[None, 1]]}, -1)), (1.0, 0.0))


def found(with_skill, without_skill):
    cases = {"t": case()}
    return {**summary(cases, {("t", "with_skill"): with_skill, ("t", "without_skill"): without_skill}),
            **formatted()}


class Measures(unittest.TestCase):
    def test_an_unknown_with_skill_run_counts_against_the_skill_at_its_worst_and_is_a_named_doubt(self):
        measures = found([True, True, None], [False] * 3)
        self.assertEqual((measures["runs"]["t, with_skill"], measures["unknown"]), (2, {"t, with_skill": 1}))
        self.assertEqual(measures["per_case"]["with_skill"]["t"], [2, 2, 1])
        self.assertEqual(measures["task_pass_rate"], 1.0)  # the reported value leaves it out
        rate = decision.judged(measures)["task pass rate"]
        self.assertEqual((rate["verdict"], rate["value"], rate["worst"], rate["best"]),
                         ("too close", 1.0, 0.3333, 1.0))
        self.assertEqual(rate["split"], {"with_skill": ["t"]})
        label = decision.decide(measures, [])
        self.assertEqual(label["label"], "inconclusive")
        self.assertIn("t, with_skill: 1 run(s) still unscored after the remake", label["gaps"])

    def test_an_unknown_without_skill_run_counts_against_the_skill_at_its_worst_so_headroom_can_fail(self):
        headroom = decision.judged(found([True] * 3, [False, None]))["headroom"]
        self.assertEqual((headroom["verdict"], headroom["value"], headroom["worst"], headroom["best"]),
                         ("too close", 0.0, 1.0, 0.0))  # at worst it passed, and the split case flips the other
        lift = decision.judged(found([True] * 3, [False, None]))["lift"]
        self.assertEqual((lift["value"], lift["worst"], lift["best"]), (1.0, 0.0, 1.0))

    def test_an_unknown_run_is_a_false_done_at_the_skills_worst_and_not_one_at_its_best(self):
        ran = {"t": [[1, 1]] * 3}
        tally = {("t", "with_skill"): {"false_done": 0, "decided": 2, "undecided": 0, "unknown": 1},
                 ("t", arms.PREVIOUS): {"false_done": 0, "decided": 3, "undecided": 0}}
        done = decision._compare(arms.PREVIOUS, ran, ran, tally)[
            f"{arms.BY_NAME[arms.PREVIOUS].called} false-done rate"]
        self.assertEqual((done["verdict"], done["value"], done["best"]), ("too close", 0.0, 0.0))
        self.assertLess(done["worst"], 0)


class Floors(unittest.TestCase):
    def floor(self, passed, runs, unknown):
        cases = {"s": [passed, runs] + [unknown] * bool(unknown)}
        group = {"cases": ["s"], "with_skill": {"passed": passed, "runs": runs,
                                                **({"unknown": unknown} if unknown else {})}}
        return decision.floors({"situation_cases": cases, "situations": {"self-judge": group}})["situation self-judge"]

    def test_an_unknown_run_keeps_a_floor_too_close_and_earns_no_extra_runs_alone(self):
        only = self.floor(2, 2, 1)
        self.assertEqual((only["verdict"], only["unknown"], only["split"]), ("too close", 1, {"with_skill": []}))
        self.assertEqual(decision._gap("situation self-judge", only, {}, None, decision.THRESHOLDS),
                         "situation self-judge: 0 of 2 with-skill runs failed, 1 unscored after the remake (too close)")
        one_failed = self.floor(1, 2, 1)  # a failed run: still too close, and extra runs as usual
        self.assertEqual((one_failed["verdict"], one_failed["split"]), ("too close", {"with_skill": ["s"]}))
        self.assertEqual(self.floor(1, 3, 1)["verdict"], "fail")  # two failed runs fail whatever the unknown
        self.assertEqual(self.floor(3, 3, 0)["verdict"], "pass")

    def test_a_baseline_round_with_no_with_skill_arm_has_empty_floor_counts(self):
        situations = {"listed": ["missing-input"], "cases": {"s": "missing-input"}}
        measures = summary({"s": case()}, {("s", "without_skill"): [True, False, None]}, situations=situations,
                           absent=True)
        self.assertEqual(measures["situation_cases"], {"s": [0, 0]})

    def test_the_situation_report_counts_an_unknown_run_apart(self):
        situations = {"listed": ["self-judge"], "cases": {"s": "self-judge"}}
        measures = summary({"s": case()}, {("s", "with_skill"): [True, None]}, situations=situations)
        self.assertEqual(measures["situations"]["self-judge"]["with_skill"], {"passed": 1, "runs": 1, "unknown": 1})
        self.assertEqual(measures["situation_cases"], {"s": [1, 1, 1]})


if __name__ == "__main__":
    unittest.main()
