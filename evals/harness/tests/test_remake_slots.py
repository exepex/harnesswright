"""A slot remade because its own page was not settled (doc 12, Remakes): its first try set aside where no reader
scores it, by moves a stop can never leave half done, one remake shared with a void's, and every count of tries
reading the try set aside."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import test_runs
from test_gate import Upstream
from test_host import FAKE
from test_runs import JAIL, VERSION

import agreement
import gates
import rounds
import runs


@unittest.skipIf(JAIL, f"no containment on this machine: {JAIL}")
class Unsettled(test_runs.Round):
    run_one = test_runs.Runs.run_one  # its runs, not its tests

    def setUp(self):
        super().setUp()
        self.upstream = Upstream()
        self.addCleanup(self.upstream.close)
        self.tool = self.tmp / "tool"
        shutil.copytree(FAKE, self.tool, ignore=shutil.ignore_patterns("adapter.py", "__pycache__"))
        self.adapter = rounds.adapter("fakehost", self.repo / "adapters")

    def first(self):
        """A made run with its checks and kept grade, then marked unsettled: (record, its result, its folder)."""
        record = self.plan()
        made = self.run_one(record)
        path = self.store / "r1" / "runs" / made["key"]
        (path / "checks.json").write_text('{"verdicts": []}\n')
        kept = self.store / "r1" / runs.KEPT_GRADES
        kept.mkdir(parents=True, exist_ok=True)
        (kept / f"{made['key']}.json").write_text('{"first": true}\n')
        runs._mark(path / runs.UNSETTLED, ["q3: no settled answer on its own page"])
        return record, made, path

    def test_the_first_try_goes_aside_and_the_slot_is_made_again_once(self):
        record, made, path = self.first()
        again = self.run_one(record)
        aside = path / runs.UNSETTLED_RUNS / "0"
        self.assertEqual((again["status"], again["key"]), ("made", made["key"]))
        self.assertEqual(sorted(p.name for p in aside.iterdir()), ["bundle", "checks.json", "grade.json"])
        self.assertFalse((self.store / "r1" / runs.KEPT_GRADES / f"{made['key']}.json").exists())
        self.assertFalse((path / "checks.json").exists())
        self.assertEqual(runs.tries(path), [("unsettled", aside / "bundle")])
        (path / "checks.json").write_text('{"verdicts": ["remade"]}\n')
        self.assertEqual(self.run_one(record)["status"], "kept")  # the remake is kept, and never moved
        self.assertEqual(json.loads((path / "checks.json").read_text()), {"verdicts": ["remade"]})
        self.assertEqual(json.loads((aside / "grade.json").read_text()), {"first": True})

    def half(self, moved):
        """A stop after the moves `moved` of the first try's kept grade and checks, then the next entry."""
        record, made, path = self.first()
        aside = path / runs.UNSETTLED_RUNS / "0"
        aside.mkdir(parents=True)
        if "grade" in moved:
            os.rename(self.store / "r1" / runs.KEPT_GRADES / f"{made['key']}.json", aside / "grade.json")
        if "checks" in moved:
            os.rename(path / "checks.json", aside / "checks.json")
        self.assertEqual(self.run_one(record)["status"], "made")
        self.assertEqual(sorted(p.name for p in aside.iterdir()), ["bundle", "checks.json", "grade.json"])

    def test_a_stop_after_the_grade_moved_is_finished_on_the_next_entry(self):
        self.half(["grade"])

    def test_a_stop_after_the_grade_and_checks_moved_is_finished_on_the_next_entry(self):
        self.half(["grade", "checks"])

    def test_a_slot_remade_for_its_page_whose_remake_voids_is_empty_never_tried_a_third_time(self):
        record, made, path = self.first()
        void = self.run_one(record, version={**VERSION, "version": "fakehost 2.0"})
        self.assertEqual(void["status"], "void")
        self.assertEqual(self.run_one(record)["status"], "empty")


class Counts(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_the_load_stop_counts_a_first_try_set_aside_as_a_loaded_try(self):
        made = [{"key": f"k{n}", "status": "made", "pinned": True} for n in range(8)]
        (self.tmp / "runs" / "k0").mkdir(parents=True)
        runs._mark(self.tmp / "runs" / "k0" / runs.UNSETTLED, ["q3"])  # loaded, set aside, remade
        runs._mark(self.tmp / "runs" / "k0" / runs.UNLOADED, ["no load"])  # the remake missed once, then loaded
        gates.pinned_stop(SimpleNamespace(folder=self.tmp), made)  # 1 miss in 10 tries: at the line, no stop
        (self.tmp / "runs" / "k0" / runs.UNSETTLED).unlink()
        with self.assertRaisesRegex(gates.Stop, "1 of 9 pinned tries"):  # without it, 1 in 9 would stop
            gates.pinned_stop(SimpleNamespace(folder=self.tmp), made)

    def test_agreement_counts_the_page_of_a_first_try_set_aside(self):
        def page(answer):
            return {"case": "s/c", "asked": ["q1"], "graders": [{"sheet": {"answers": [{"id": "q1", "answer": a}]}}
                                                                for a in ("yes", answer)]}
        (self.tmp / "grades" / "a1" / "runs").mkdir(parents=True)
        (self.tmp / "grades" / "a1" / "runs" / "k.json").write_text(json.dumps(page("yes")))
        found = agreement.questions(self.tmp, "a1", [{"key": "k"}])
        self.assertEqual(found["questions"]["s/c q1"]["agreement"]["pages"], 1)
        first = self.tmp / "runs" / "k" / runs.UNSETTLED_RUNS / "0"
        first.mkdir(parents=True)
        (first / "grade.json").write_text(json.dumps({key: v for key, v in page("no").items() if key != "case"}))
        found = agreement.questions(self.tmp, "a1", [{"key": "k"}])
        self.assertEqual({k: found["questions"]["s/c q1"]["agreement"][k] for k in ("agreed", "pages")},
                         {"agreed": 1, "pages": 2})


if __name__ == "__main__":
    unittest.main()
