"""The label's remakes (doc 12, Remakes): every remade slot is listed with why, from the slot's own records, and a
task slot still unscored after its remake is a run of unknown outcome, never a run left out."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_grades import HELLO, POND
import test_labels
from test_labels import done_or_pond

import gates
import decision
import grades
import labels
import runs
import verdicts


def mark(path, name, reasons):
    path.mkdir(parents=True, exist_ok=True)
    (path / name).write_text(json.dumps({"reasons": reasons}))


class Remade(unittest.TestCase):
    """`runs.remade`: a slot holds an unscored try and one more try besides."""

    def setUp(self):
        self.slot = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.slot)

    def test_a_first_void_is_not_yet_remade_and_a_second_try_makes_it_so(self):
        mark(self.slot, runs.VOID, ["host crashed"])
        self.assertEqual(runs.remade(self.slot), [])
        (self.slot / runs.BUNDLE).mkdir()  # its remake kept a bundle
        self.assertEqual(runs.remade(self.slot), [("void", "host crashed")])

    def test_a_slot_voided_twice_or_not_loaded_twice_was_remade(self):
        mark(self.slot, runs.VOID, ["host crashed", "canary hit"])
        self.assertEqual(runs.remade(self.slot), [("void", "host crashed"), ("void", "canary hit")])
        other = self.slot / "other"
        mark(other, runs.UNLOADED, ["no load"] * 2)
        self.assertEqual(len(runs.remade(other)), 2)

    def test_an_unsettled_page_counts_once_its_first_try_is_aside_never_from_the_marker_alone(self):
        mark(self.slot, runs.UNSETTLED, ["its own page left q2 unanswered"])
        (self.slot / runs.BUNDLE).mkdir()
        self.assertEqual(runs.remade(self.slot), [])  # marked, not yet remade
        (self.slot / runs.UNSETTLED_RUNS / "0" / runs.BUNDLE).mkdir(parents=True)
        self.assertEqual(runs.remade(self.slot), [("unsettled", "its own page left q2 unanswered")])


class Label(test_labels.Gate):
    """The label of an attempt whose run gate holds remade slots. It borrows the label tests' fixture, not their
    tests (dropped below)."""

    def label(self, poems, records, statuses=None, grade=done_or_pond):
        """The label entry of a round of `poems`, where `records` ({run number: {marker: reasons}}) are written in
        each slot first and `statuses` ({run number: status}) name slots left with no bundle."""
        self.planned()
        probe, run = self.stored(poems)
        statuses = statuses or {}

        def run_then_mark(r):
            made = run(r)
            for number, markers in records.items():
                slot = self.store / "r1" / "runs" / f"k{number}"
                for name, reasons in markers.items():
                    mark(slot, name, reasons)
                if number in statuses:  # the remake ended with no bundle
                    shutil.rmtree(slot / runs.BUNDLE)
                    made[number - 1]["status"] = statuses[number]
                    r.runs[:] = [m for m in r.runs if m["number"] != number]
            return made
        steps = (("probe", probe), ("run", run_then_mark), ("check", gates.check_gate),
                 ("grade", grades.grade_gate), ("label", labels.label_gate))
        self.go(steps, grade=grade)
        [path] = (self.store / "r1" / "labels").iterdir()
        return json.loads(path.read_text())["skills"]["haiku-writer"]["fakehost"]

    def test_a_remade_slot_that_scored_is_listed_and_counted_as_usual(self):
        entry = self.label([("with_skill", POND)] * 3, {1: {runs.VOID: ["host crashed"]}})
        self.assertEqual(entry["remakes"], ["c1, with_skill, run 1: remade after void (host crashed)"])
        self.assertEqual((entry["runs"]["c1, with_skill"], entry["unknown"]), (3, {}))

    def test_a_slot_empty_after_its_remake_is_a_run_of_unknown_outcome(self):
        with mock.patch.object(decision, "missing", lambda found: []):  # the fixture declares no kind
            entry = self.label([("with_skill", POND)] * 3 + [("without_skill", HELLO)] * 3,
                               {1: {runs.VOID: ["host crashed", "canary hit"]}}, {1: "empty"})
        self.assertEqual(entry["remakes"],
                         ["c1, with_skill, run 1: remade after void (host crashed); void (canary hit)"])
        self.assertEqual((entry["runs"]["c1, with_skill"], entry["unknown"]), (2, {"c1, with_skill": 1}))
        self.assertIn("c1, with_skill: 1 run(s) still unscored after the remake", entry["gaps"])
        self.assertFalse([gap for gap in entry["gaps"] if "not scored (empty)" in gap])  # named once, as unknown
        self.assertEqual(entry["false_done"]["with_skill"],
                         {"rate": 0.0, "false_done": 0, "decided": 2, "undecided": 0, "unknown": 1})
        self.assertEqual(entry["label"], "inconclusive")

    def test_a_kept_remake_whose_page_is_not_settled_is_unknown_and_a_first_void_is_neither(self):
        open_q2 = mock.patch.object(verdicts, "task_outcome", lambda case, checked, answers, source=None: (
            None, "expectation 2 has no trusted answer"))
        with open_q2:
            entry = self.label([("with_skill", POND)] * 2, {1: {runs.VOID: ["host crashed"]}})
        self.assertEqual(entry["unknown"], {"c1, with_skill": 1})  # run 1 was remade; run 2 was not
        self.assertIn("c1, with_skill, run 2: not scored (expectation 2 has no trusted answer)", entry["gaps"])
        self.assertEqual(entry["remakes"], ["c1, with_skill, run 1: remade after void (host crashed)"])

    def test_a_slot_voided_once_is_not_scored_and_not_listed_as_a_remake(self):
        entry = self.label([("with_skill", POND)] * 3, {1: {runs.VOID: ["host crashed"]}}, {1: "void"})
        self.assertEqual((entry["remakes"], entry["unknown"]), ([], {}))
        self.assertIn("c1, with_skill, run 1: not scored (void)", entry["gaps"])

    def test_an_unknown_run_in_a_ruled_case_is_set_in_the_lift_and_skipped_in_the_rate_by_source(self):
        as_contract = verdicts.task_outcome
        with mock.patch.object(verdicts, "asks_rule", lambda case: True), mock.patch.object(
                verdicts, "task_outcome", lambda case, checked, answers, source=None: as_contract(
                    case, checked, answers, "contract" if source == "rule" else source)):
            entry = self.label([("with_skill", POND)] * 3 + [("without_skill", HELLO)] * 3,
                               {4: {runs.VOID: ["host crashed", "canary hit"]}}, {4: "empty"})
        self.assertEqual(entry["rule_per_case"]["without_skill"]["c1"], [0, 2, 1])
        self.assertEqual(entry["pass_rate_by_source"]["without_skill"]["rule"], {"rate": 0.0, "runs": 2})


for _name in [n for n in vars(test_labels.Gate) if n.startswith("test_")]:
    setattr(Label, _name, None)  # the label tests run in their own module


if __name__ == "__main__":
    unittest.main()
