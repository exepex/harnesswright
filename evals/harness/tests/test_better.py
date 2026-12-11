"""The "better" bar (doc 12, Labels by kind): a skill must beat the borrowed skill it could be replaced by, on pass
rate or false-done rate, and be no worse on either; a tie fails, and its gap never reads as ours being worse."""

import types
import unittest
from unittest import mock

from test_verdicts import formatted, with_rule

import arms
import decision
import verdicts

NOTHING = {"listed": [], "cases": {}}


def measured(ours, theirs, done=0, done_theirs=0, previous=None):
    """The measures of a skill on task case `t` and each comparison arm's false-done tally: `ours` and `theirs` are
    the outcomes of the with-skill and borrowed runs, `done` and `done_theirs` their false dones out of 3 decided."""
    cases = {"t": types.SimpleNamespace(kind="task", expectations=[])}
    scored = {("t", "with_skill"): list(ours), ("t", "without_skill"): [False] * len(ours),
              ("t", arms.BORROWED): list(theirs)}
    compared = (arms.BORROWED,)
    tally = {("t", "with_skill"): {"false_done": done, "decided": 3, "undecided": 0},
             ("t", arms.BORROWED): {"false_done": done_theirs, "decided": 3, "undecided": 0}}
    if previous is not None:
        scored[("t", arms.PREVIOUS)], compared = list(previous), (arms.PREVIOUS, arms.BORROWED)
        tally[("t", arms.PREVIOUS)] = {"false_done": 0, "decided": 3, "undecided": 0}
    return {**verdicts.summary(with_rule(cases), scored, compared, False, NOTHING, "team",
                               handoffs=NOTHING, rules=scored), **formatted()}, tally


def label(ours, theirs, **options):
    found, tally = measured(ours, theirs, **options)
    return decision.decide(found, [], false_done=tally)


class Better(unittest.TestCase):
    def test_a_tie_with_the_borrowed_skill_is_unsupported_and_says_tied(self):
        self.assertEqual(label([True] * 3, [True] * 3), {"label": "unsupported", "gaps": [
            "tied with the borrowed skill on pass rate and false-done rate"], "verdicts": mock.ANY})

    def test_a_tie_on_pass_rate_with_no_decided_false_done_run_claims_no_false_done_tie(self):
        found, tally = measured([True] * 3, [True] * 3)
        tally = {key: {**one, "decided": 0, "false_done": 0} for key, one in tally.items()}
        self.assertIn("tied with the borrowed skill on pass rate", decision.decide(found, [], false_done=tally)["gaps"])

    def test_worse_by_one_split_case_names_each_measured_gap(self):
        found = label([True] * 3, [True] * 3, done=1)  # one false done of 3, in a split case: too close, not failed
        self.assertEqual(found["verdicts"]["borrowed false-done rate"]["verdict"], "too close")
        self.assertEqual((found["label"], found["gaps"]), ("unsupported", [
            "not better than the borrowed skill (ours ahead by: pass rate 0%, false-done rate -33%)"]))
        self.assertEqual(label([True, True, False], [True] * 3)["gaps"], [
            "not better than the borrowed skill (ours ahead by: pass rate -33%, false-done rate 0%)"])

    def test_better_on_pass_rate_or_on_false_done_rate_alone_passes(self):
        self.assertEqual(label([True] * 3, [False] * 3)["label"], "verified")
        self.assertEqual(label([True] * 3, [True] * 3, done_theirs=2)["label"], "verified")  # fewer false dones

    def test_better_on_one_but_worse_on_the_other_is_unsupported_for_the_worse_one_only(self):
        found = label([True] * 3, [False] * 3, done=2)
        self.assertEqual(found["label"], "unsupported")
        self.assertEqual(found["gaps"], ["false-done rate 2 of 3 above the borrowed skill's 0 of 3"])

    def test_a_split_case_that_decides_better_is_too_close_with_both_arms_split_cases_named(self):
        found, tally = measured([True, True, False], [True, True, True], done_theirs=0)
        tally[("t", arms.BORROWED)] = {"false_done": 1, "decided": 3, "undecided": 0}
        verdict = decision.judged(found, false_done=tally)["borrowed better"]
        self.assertEqual(verdict["verdict"], "too close")
        self.assertEqual(verdict["split"], {"with_skill": ["t"], arms.BORROWED: ["t"]})

    def test_the_previous_version_is_held_to_not_worse_only(self):
        found, tally = measured([True] * 3, [False] * 3, previous=[True] * 3)
        names = sorted(decision.judged(found, false_done=tally))
        self.assertNotIn("previous better", names)
        self.assertIn("borrowed better", names)
        self.assertEqual(decision.decide(found, [], false_done=tally)["label"], "verified")  # a tie with it passes


if __name__ == "__main__":
    unittest.main()
