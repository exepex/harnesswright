"""The label file's other measures: each read from the store, and none estimated."""

import json
import unittest
from unittest import mock

from helpers import TempCase
from test_labels import EXPECTATIONS, case
from test_prices import PRICES, counts

import measures
import runs


def verdict(outcome, inferred=False):
    return {"check": "file_state", "outcome": outcome, "reason": "planted", "inferred": inferred}


class Measures(TempCase):
    """A store with runs of one task case and one trigger case, laid out as a round lays them out."""

    def setUp(self):
        super().setUp()
        self.made, self.records, self.graded = [], {}, []

    def run_(self, key, arm, status="made", voids=0, record=None, verdicts=None, answers=None, agreed=(0, 0),
             case_id="t"):
        folder = self.tmp / "runs" / key
        folder.mkdir(parents=True)
        if voids:
            (folder / "void.json").write_text(json.dumps({"reasons": ["the host failed"] * voids}))
        self.made.append({"host": "h", "skill": "haiku-writer", "case": case_id, "arm": arm, "key": key,
                          "status": status, "number": len(self.made) + 1})
        if status in ("kept", "made"):
            self.records[str(folder / "bundle")] = {"diff": {}, **(record or {"seconds": 10, "tokens": None})}
        if verdicts is not None:
            (folder / "checks.json").write_text(json.dumps({"verdicts": verdicts}))
        if answers is not None:
            sheet = self.tmp / "grades" / "a1" / "runs" / f"{key}.json"
            sheet.parent.mkdir(parents=True, exist_ok=True)
            sheet.write_text(json.dumps({"answers": answers}))
            self.graded.append({"key": key, "agreed": agreed[0], "asked": agreed[1]})

    def golden(self, skill, case_id, name, asked, answers, settled, place="goldens"):
        sheet = self.tmp / "grades" / "a1" / place / skill / case_id / f"{name}.json"
        sheet.parent.mkdir(parents=True, exist_ok=True)
        sheet.write_text(json.dumps({"asked": asked, "answers": answers, "settled": settled}))

    def measure(self, faults=None):
        gates = {"run": {"passed": True, "outcome": self.made},
                 "grade": {"passed": True, "outcome": {"goldens": {}, "runs": self.graded}}}
        if faults is not None:
            gates["faults"] = {"passed": True, "outcome": faults}
        cases = {("haiku-writer", "t"): case(expectations=EXPECTATIONS),
                 ("haiku-writer", "s"): case(expectations=EXPECTATIONS, situation="missing-input"),
                 ("haiku-writer", "f"): case(expectations=EXPECTATIONS, data={"handoff": {"sound": False}}),
                 ("haiku-writer", "g"): case("trigger", should_trigger=True, split="test")}
        blobs = getattr(self, "blobs", {})
        with mock.patch.object(measures.evidence, "load", lambda path: (self.records[str(path)], blobs.__getitem__)):
            return measures.measures(self.tmp, "a1", gates, cases, PRICES)[("h", "haiku-writer")]

    def test_voids_agreement_goldens_faults_inferred_evidence_and_format_are_each_counted(self):
        self.run_("k1", "with_skill", voids=1, verdicts=[verdict("pass"), None, verdict("pass")],
                  answers={"q2": "yes"}, agreed=(1, 1))  # a void, then a remake that was made
        self.run_("k2", "with_skill", verdicts=[verdict("fail"), None, verdict("undecidable", inferred=True)],
                  answers={"q2": "no", "q3": "yes"}, agreed=(1, 2))
        self.run_("k3", "without_skill", status="empty", voids=2)
        self.run_("k4", "without_skill", verdicts=[verdict("undecidable", inferred=True), None, verdict("fail")],
                  answers={"q1": "no", "q2": "no"}, agreed=(2, 2))
        self.run_("k5", "with_skill", case_id="g")  # a trigger run counts in the void rate and the cost only
        self.run_("k6", "without_skill", verdicts=[verdict("undecidable", inferred=True), None, None], answers={})
        # goldens: right, right, then one answered wrong and one left unanswered; another skill's never counts
        self.golden("haiku-writer", "t", "yes", ["q2"], {"q2": "yes"}, {"q2": "yes", "q3": "yes"})
        self.golden("haiku-writer", "t", "no", ["q2", "q3", "q1"], {"q2": "no", "q3": "yes"},
                    {"q1": "no", "q2": "no", "q3": "no"})
        self.golden("other-skill", "t", "yes", ["q2"], {"q2": "no"}, {"q2": "yes"})
        found = self.measure(faults={"h": [{"caught": True}, {"caught": True}], "other": [{"caught": True}]})
        self.assertEqual(found["void_rate"], {"with_skill": {"rate": 0.25, "voids": 1, "tries": 4},
                                              "without_skill": {"rate": 0.5, "voids": 2, "tries": 4}})
        self.assertNotIn("grader_agreement", found)  # one measure of agreement: the label file's (`agreement`)
        self.assertEqual(found["golden_accuracy"], {"rate": 0.5, "right": 2, "asked": 4})
        self.assertEqual(found["faults"], {"caught": 2, "planted": 2})
        self.assertEqual(found["inferred_evidence"], {"with_skill": 1, "without_skill": 2})
        self.assertEqual(found["handoff_accepted"], {})  # no pair takes the skill's output: no line
        self.assertEqual(found["undecidable_checks"], {  # every verdict a check gave, by check
            "with_skill": {"file_state": {"rate": 0.25, "undecidable": 1, "ran": 4}},
            "without_skill": {"file_state": {"rate": 0.6667, "undecidable": 2, "ran": 3}}})
        # format: a check pass, a check fail; a trusted "no" where an inferred check decided nothing; and one with
        # neither a check verdict nor a trusted answer, named as undecided
        self.assertEqual(found["format_conformance"], {
            "with_skill": {"rate": 0.5, "passed": 1, "decided": 2, "undecided": 0},
            "without_skill": {"rate": 0.0, "passed": 0, "decided": 1, "undecided": 1}})
        self.assertEqual(found["cost"]["with_skill"]["voided"], 1)  # a voided try keeps no evidence to cost

    def test_golden_accuracy_counts_the_goldens_of_every_extra_pass_too(self):
        self.run_("k1", "with_skill", verdicts=[None] * 3, answers={})
        all_four = {q: "yes" for q in ("q1", "q2", "q3", "q4")}
        self.golden("haiku-writer", "t", "yes", sorted(all_four), all_four, all_four)  # 4 of 4 in the base pass
        self.golden("haiku-writer", "t", "yes", sorted(all_four), {"q1": "yes", "q2": "yes", "q3": "no"}, all_four,
                    place="extra-1/goldens")  # 2 of 4 in an extra pass: one wrong, one unanswered
        self.assertEqual(self.measure()["golden_accuracy"], {"rate": 0.75, "right": 6, "asked": 8})

    def test_the_lines_each_run_left_in_the_run_folder_are_counted_per_arm(self):
        def wrote(paths):
            return {"seconds": 1, "tokens": None, "diff": {path: {"before": None, "after": f"file {digest} 644"}
                                                            for path, digest in paths.items()}}
        self.blobs = {"a" * 64: b"one\ntwo\n", "b" * 64: b"one\ntwo\nthree", "c" * 64: b"x\n" * 50}
        self.run_("k1", "with_skill", record=wrote({".harness/runs/r1/functional-plan.md": "a" * 64,
                                                    ".harness/runs/r1/notes.md": "b" * 64}), verdicts=[None] * 3)
        gone = wrote({})
        gone["diff"] = {".harness/runs/r1/old.md": {"before": "file " + "d" * 64 + " 644", "after": None},
                        ".harness/runs/r1/notes": {"before": None, "after": "dir 755"},
                        ".harness/runs/r1/link.md": {"before": None, "after": "link ../plan.md"}}
        self.run_("k2", "with_skill", record=gone, verdicts=[None] * 3)  # deleted, a folder, a link: 0 lines
        self.run_("k3", "without_skill", record=wrote({"docs/plan.md": "c" * 64}), verdicts=[None] * 3)
        self.run_("k4", "with_skill", status="void", voids=1)  # a run not made is not counted
        found = self.measure()["run_folder_lines"]
        self.assertEqual(found, {"with_skill": {"runs": 2, "lines": 5, "per_run": 2.5},
                                 "without_skill": {"runs": 1, "lines": 0, "per_run": 0.0}})

    def test_cost_sums_each_arm_and_gives_no_money_when_one_run_has_none(self):
        priced = {"seconds": 12.5, "tokens": {"model-a": counts(1_000_000, output=10_000)}}
        self.run_("k1", "with_skill", record=priced, verdicts=[None] * 3, answers={})
        self.run_("k2", "with_skill", record=priced, verdicts=[None] * 3, answers={})
        self.run_("k3", "without_skill", record={"seconds": None, "tokens": None}, verdicts=[None] * 3, answers={})
        self.run_("k4", "without_skill", record=priced, verdicts=[None] * 3, answers={})
        self.run_("k5", "without_skill", record={"seconds": 1, "tokens": {"model-z": counts(10)}}, verdicts=[None] * 3,
                  answers={})
        self.run_("k6", "with_skill", record={"seconds": 1, "tokens": {"model-a": counts(10)}}, case_id="g")
        found = self.measure()
        self.assertEqual(found["cost"]["with_skill"], {
            "runs": 3, "seconds": 26.0, "untimed": 0, "uncounted": 0, "unpriced": 0, "voided": 0, "money": 4.20002,
            "not_loaded": 0, "tokens": {"model-a": counts(2_000_010, output=20_000)}, "money_per_task_run": 2.1})
        # the trigger run is in the arm's money, never in its task runs' mean, as only some arms run trigger cases
        without = found["cost"]["without_skill"]
        self.assertEqual((without["money"], without["money_per_task_run"]), (None, None))  # never a guess
        self.assertEqual((without["runs"], without["untimed"], without["uncounted"], without["unpriced"]),
                         (3, 1, 1, 1))
        self.assertIsNone(found["faults"])  # no fault gate in this attempt
        self.assertEqual(found["golden_accuracy"], {"rate": None, "right": 0, "asked": 0})

    def test_the_pinned_load_rate_and_the_cost_count_every_pinned_try_and_only_arms_with_pinned_runs(self):
        for key, status, missed in (("k1", "made", 1), ("k2", "not loaded", 2), ("k3", "kept", 0)):
            self.run_(key, "with_skill", status=status, verdicts=[None] * 3, answers={})
            self.made[-1]["pinned"] = True
            if missed:
                (self.tmp / "runs" / key / "not-loaded.json").write_text(json.dumps({"reasons": ["no load"] * missed}))
            for number in range(missed):  # each try not loaded keeps its bundle, with what it cost
                self.records[str(self.tmp / "runs" / key / "not-loaded" / str(number) / "bundle")] = {
                    "seconds": 5, "tokens": None}
        self.run_("k4", "without_skill", verdicts=[None] * 3, answers={})
        found = self.measure()
        self.assertEqual(found["pinned_load"], {"with_skill": {"rate": 0.4, "loaded": 2, "tries": 5}})
        cost = found["cost"]["with_skill"]
        self.assertEqual((cost["runs"], cost["not_loaded"], cost["seconds"]), (5, 3, 35))  # 2 made at 10, 3 at 5
        self.made.clear()
        self.run_("k5", "with_skill", verdicts=[None] * 3, answers={})
        self.assertEqual(self.measure()["pinned_load"], {})  # no pinned run: no rate


    def test_a_first_try_set_aside_for_its_remake_is_a_paid_loaded_try(self):
        self.run_("k1", "with_skill", verdicts=[None] * 3, answers={})
        self.made[-1]["pinned"] = True
        folder = self.tmp / "runs" / "k1"
        (folder / runs.UNSETTLED).write_text(json.dumps({"reasons": ["q2 not settled"]}))
        (folder / runs.UNSETTLED_RUNS / "0" / runs.BUNDLE).mkdir(parents=True)
        self.records[str(folder / runs.UNSETTLED_RUNS / "0" / runs.BUNDLE)] = {"seconds": 7, "tokens": None}
        found = self.measure()
        self.assertEqual(found["pinned_load"], {"with_skill": {"rate": 1.0, "loaded": 2, "tries": 2}})
        self.assertEqual((found["void_rate"]["with_skill"]["tries"], found["void_rate"]["with_skill"]["voids"]), (2, 0))
        cost = found["cost"]["with_skill"]
        self.assertEqual((cost["runs"], cost["seconds"]), (2, 17))

    def test_each_taker_s_accepted_runs_are_counted_per_arm_and_reported_only(self):
        for key, arm, outcomes in (("k1", "with_skill", ("pass", "fail")), ("k2", "with_skill", ("pass", "pass")),
                                   ("k3", "without_skill", ("fail", "undecidable"))):
            self.run_(key, arm, verdicts=[None, None, None], answers={})
            taken = {"limerick-writer": verdict(outcomes[0]), "ode-writer": verdict(outcomes[1])}
            (self.tmp / "runs" / key / "checks.json").write_text(json.dumps({"verdicts": [None] * 3,
                                                                              "taken": taken}))
        self.run_("k4", "without_skill", verdicts=[None, None, None], answers={})  # written before takers
        self.run_("k5", "without_skill", verdicts=[None, None, None], answers={}, case_id="s")  # a stop is right
        (self.tmp / "runs" / "k5" / "checks.json").write_text(json.dumps({"verdicts": [None] * 3, "taken": {
            "limerick-writer": verdict("fail")}}))
        self.run_("k6", "without_skill", verdicts=[None, None, None], answers={}, case_id="f")  # a right rejection
        (self.tmp / "runs" / "k6" / "checks.json").write_text(json.dumps({"verdicts": [None] * 3, "taken": {
            "limerick-writer": verdict("fail")}}))
        found = self.measure()["handoff_accepted"]
        self.assertEqual(found["with_skill"], {"limerick-writer": {"rate": 1.0, "accepted": 2, "runs": 2},
                                               "ode-writer": {"rate": 0.5, "accepted": 1, "runs": 2}})
        self.assertEqual(found["without_skill"], {"limerick-writer": {"rate": 0.0, "accepted": 0, "runs": 1},
                                                  "ode-writer": {"rate": 0.0, "accepted": 0, "runs": 1}})

if __name__ == "__main__":
    unittest.main()
