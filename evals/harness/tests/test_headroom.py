"""Headroom (doc 12, Verdicts): the without-skill arm's rule-question pass rate at most the bar of 10 · Skills,
decided by the one rule; no headroom leaves a team skill's label inconclusive, never unsupported. Lift and headroom
read rule outcomes alone (doc 12, Rule questions)."""

import unittest

from test_verdicts import case, decided, formatted, measured, summary, with_rule

import labels
import verdicts


class Headroom(unittest.TestCase):
    def test_headroom_is_the_without_skill_arm_at_most_70_percent_by_the_one_rule(self):
        def headroom(baseline):
            return verdicts.judged(measured(baseline=baseline)).get("headroom")
        self.assertEqual(headroom((0, 0, 0)), {"verdict": "pass", "value": 0.0, "best": 0.0, "worst": 0.0,
                                               "split": {"without_skill": []}})
        self.assertEqual(headroom((1, 1, 0))["verdict"], "too close")  # 67%: 33% at best, 100% at worst
        self.assertEqual(headroom((1, 1, 1, 1, 1, 1, 1, 1, 1, 0))["verdict"], "fail")  # 80% even at best
        self.assertEqual(headroom((1, 1, 1, 1, 1, 1, 0, 0, 0, 0))["verdict"], "pass")  # 70% at worst: the bar holds
        internal = {**summary({"t": case()}, {("t", "with_skill"): [True] * 3}, kind="internal"), **formatted()}
        self.assertNotIn("headroom", verdicts.judged(internal))  # an internal skill has no without-skill arm
        self.assertNotIn("headroom", verdicts.judged(measured() | {"kind": None}))  # a team skill's measure only

    def test_no_headroom_is_inconclusive_never_unsupported_and_too_close_earns_extra_runs(self):
        lifted = decided(measured(task=(1,) * 10, baseline=(1,) * 9 + (0,)), [])  # 90%: its lift too close is moot
        self.assertEqual(lifted, {"label": "inconclusive", "gaps": [
            ("no headroom: without the skill 90% of runs passed the rule questions, above the bar of 70%, "
             "so lift cannot show")]})
        floor = measured(task=(1,) * 9 + (0,), baseline=(1,) * 10)  # another too-close measure is still named
        self.assertEqual(decided(floor, [])["label"], "inconclusive")
        self.assertEqual(decided(floor, [])["gaps"], [
            "no lift over the baseline on the rule questions (90% with the skill, 100% without)",
            ("no headroom: without the skill 100% of runs passed the rule questions, above the bar of 70%, "
             "so lift cannot show"),
            "task pass rate too close: 90% as measured, 80% at worst, 100% at best"])
        failing = decided(measured(task=(1, 0, 0), baseline=(1, 1, 1)), [])  # a failed measure still names its gap
        self.assertEqual(failing, {"label": "unsupported", "gaps": ["task pass rate 33% below 90%"]})
        close = verdicts.decide(measured(baseline=(1, 1, 0)), [])
        self.assertEqual((close["label"], close["gaps"]), ("too close", [
            "headroom too close: 67% as measured, 100% at worst, 33% at best",
            "lift too close: 33% as measured, 0% at worst, 67% at best"]))
        self.assertEqual(close["verdicts"]["headroom"]["split"], {"without_skill": ["t"]})

    def test_no_headroom_stands_beside_a_lift_that_passes_and_is_named_beside_any_other_reason(self):
        four = {i: case() for i in "tuvw"}  # without the skill three cases pass and one fails, none split: 75%
        scored = {**{(i, "with_skill"): [True] * 3 for i in four},
                  **{(i, "without_skill"): [i != "t"] * 3 for i in four}}
        found = {**summary(four, scored), **formatted()}
        self.assertEqual(verdicts.judged(found)["lift"]["verdict"], "pass")  # 25% even at worst
        no_room = ("no headroom: without the skill 75% of runs passed the rule questions, above the bar of 70%, "
                   "so lift cannot show")
        self.assertEqual(decided(found, []), {"label": "inconclusive", "gaps": [no_room]})
        void = "t, with_skill, run 5: not scored (void)"
        self.assertEqual(decided(found, [void]), {"label": "inconclusive", "gaps": [void, no_room]})
        baseline = {**summary({"t": case()}, {("t", "without_skill"): [True] * 3}, absent=True), **formatted()}
        label = decided(baseline, [])
        self.assertEqual((label["label"], label["gaps"][-1]), ("incomplete", no_room.replace("75%", "100%")))

    def test_lift_and_headroom_read_the_rule_outcomes_where_the_pooled_reading_would_differ(self):
        own = {**{f"f{n}": case() for n in range(3)}, "r": with_rule({"r": case()})["r"]}  # only r asks a rule
        scored = {**{(f"f{n}", arm): [True] * 3 for n in range(3) for arm in ("with_skill", "without_skill")},
                  ("r", "with_skill"): [True] * 3, ("r", "without_skill"): [False] * 3}
        rules = {("r", "with_skill"): [True] * 3, ("r", "without_skill"): [False, True, True]}  # contracts failed
        found = {**summary(own, scored, rules=rules), **formatted()}
        self.assertEqual((found["baseline_pass_rate"], found["baseline_rule_pass_rate"]), (0.75, 0.6667))
        self.assertEqual((found["rule_cases"], found["lift"]), (1, 0.3333))  # pooled: 0.25, and f never enters
        judged = verdicts.judged(found)
        self.assertEqual(judged["headroom"]["split"], {"without_skill": ["r"]})  # split on rules, not on scored
        self.assertEqual(judged["lift"]["split"], {"with_skill": [], "without_skill": ["r"]})
        clean = {**rules, ("r", "without_skill"): [False] * 3}
        found = {**summary(own, scored, rules=clean), **formatted()}  # 0% on rules where the pool gives 75%
        self.assertEqual(verdicts.judged(found)["headroom"]["verdict"], "pass")
        self.assertEqual(decided(found, []), {"label": "verified", "gaps": []})

    def test_a_scored_run_with_no_settled_rule_outcome_is_a_doubt(self):
        own = with_rule({"r": case()})
        scored = {("r", "with_skill"): [True] * 3, ("r", "without_skill"): [False] * 3}
        rules = {("r", "with_skill"): [True] * 3, ("r", "without_skill"): [False] * 2}  # one rule answer unsettled
        found = {**summary(own, scored, rules=rules), **formatted()}
        self.assertEqual(decided(found, []), {"label": "inconclusive", "gaps": [
            "r, without_skill: 2 of 3 scored run(s) settled on the rule questions"]})
        none = {**summary(own, scored, rules={("r", "with_skill"): [True] * 3}), **formatted()}  # one arm only
        self.assertIn("r, without_skill: 0 of 3 scored run(s) settled on the rule questions", decided(none, [])["gaps"])

    def test_the_lift_verdict_reads_rule_outcomes_where_the_pool_would_pass_it(self):
        own = {**{f"f{n}": case() for n in range(3)}, "r": with_rule({"r": case()})["r"]}
        scored = {**{(f"f{n}", "with_skill"): [True] * 3 for n in range(3)},
                  **{(f"f{n}", "without_skill"): [False] * 3 for n in range(3)},
                  ("r", "with_skill"): [False] * 3, ("r", "without_skill"): [False] * 3}
        rules = {("r", "with_skill"): [False] * 3, ("r", "without_skill"): [False] * 3}
        lift = verdicts.judged({**summary(own, scored, rules=rules), **formatted()})["lift"]
        self.assertEqual((lift["verdict"], lift["value"]), ("fail", 0.0))  # pooled: 75% and a pass

    def test_a_case_asks_a_rule_question_by_its_expectations_not_by_the_outcomes_that_arrived(self):
        own = with_rule({"r": case(), "s": case()})
        scored = {(i, arm): [True] * 3 for i in own for arm in ("with_skill", "without_skill")}
        rules = {("r", "with_skill"): [True] * 3, ("r", "without_skill"): [False] * 3}  # none at all for s
        found = {**summary(own, scored, rules=rules), **formatted()}
        self.assertEqual(found["rule_cases"], 2)
        self.assertEqual(decided(found, [])["gaps"], [
            "s, with_skill: 0 of 3 scored run(s) settled on the rule questions",
            "s, without_skill: 0 of 3 scored run(s) settled on the rule questions"])

    def test_a_team_skill_whose_cases_ask_no_rule_question_has_no_lift_to_measure(self):
        found = {**summary({"t": case()}, {("t", "with_skill"): [True] * 3, ("t", "without_skill"): [False] * 3},
                           rules={}), **formatted()}
        self.assertNotIn("lift", verdicts.judged(found))
        self.assertNotIn("headroom", verdicts.judged(found))
        self.assertEqual(decided(found, []), {"label": "inconclusive", "gaps": [
            "lift: no task case asks a rule question, so there is no lift to measure"]})

    def test_the_label_passes_each_scored_runs_rule_outcome_by_case_and_arm(self):
        by_source = {"with_skill": {"contract": {"r": [False]}, "rule": {"r": [True, False]}},
                     "without_skill": {"rule": {"r": [False]}}}
        self.assertEqual(labels._rules(by_source), {("r", "with_skill"): [True, False],
                                                    ("r", "without_skill"): [False]})

if __name__ == "__main__":
    unittest.main()
