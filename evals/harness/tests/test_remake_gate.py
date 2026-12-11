"""The remakes gate (doc 12, Remakes): which slots an attempt owes a remake, the marker it writes, the next attempt
the round starts by itself, and which attempt is the round's result (`remakes.final`)."""

import json
import unittest
from types import SimpleNamespace
from unittest import mock

from helpers import TempCase
from test_gates import Gated

import endings
import gates
import relabel
import remakes
import results
import runs

ASKED = {"contract": {"path": "AGENTS.md", "line": 1, "quote": "q"}}
TASK = SimpleNamespace(kind="task", expectations=[{"source": ASKED}, {"source": ASKED}, {"source": "format"}])
TRIGGER = SimpleNamespace(kind="trigger", expectations=[])
CASES = {("s", "c1"): TASK, ("s", "t1"): TRIGGER}
PASS = {"outcome": "pass"}


def made(key, status="made", case="c1", number=1):
    return {"key": key, "skill": "s", "case": case, "arm": "with_skill", "number": number, "host": "h",
            "status": status}


class Owed(TempCase):
    def slot(self, key, checks=(PASS, None, None), answers=None, untrusted=None, void=(), bundle=True):
        path = self.tmp / "runs" / key
        path.mkdir(parents=True)
        if bundle:
            (path / runs.BUNDLE).mkdir()
        (path / "checks.json").write_text(json.dumps({"verdicts": list(checks)}))
        if void:
            (path / runs.VOID).write_text(json.dumps({"reasons": list(void)}))
        if answers is not None:
            graded = self.tmp / "grades" / "a" / "runs" / f"{key}.json"
            graded.parent.mkdir(parents=True, exist_ok=True)
            graded.write_text(json.dumps({"answers": answers, "untrusted": untrusted or {}}))
        return path

    def owed(self, *entries, passes=()):
        found = {"run": {"outcome": list(entries)}, "grade": {"outcome": {"goldens": {}, "runs": []}}}
        if passes:
            found["extra runs"] = {"outcome": {"passes": [{"runs": list(passes), "goldens": {}, "grades": []}]}}
        with mock.patch.object(runs.evidence, "load"):  # a bundle that loads
            return [(m["key"], why) for m, why in remakes.owed(self.tmp, "a", CASES, found)]

    def test_a_page_left_open_with_no_answer_is_owed_and_a_scored_run_is_not(self):
        self.slot("open", answers={})  # q2 open: no check, no answer
        self.slot("passed", answers={"q2": "yes"})
        self.slot("failed", checks=({"outcome": "fail"}, None, None), answers={})  # failed, though q2 is open
        self.slot("ungraded")  # no grade record at all: q2 has no answer
        self.assertEqual(self.owed(made("open"), made("passed"), made("failed"), made("ungraded")),
                         [("open", "its own page left q2 unanswered"), ("ungraded", "its own page left q2 unanswered")])

    def test_an_untrusted_open_question_unscores_every_run_alike_and_is_never_owed(self):
        self.slot("doubted", answers={}, untrusted={"q2": "golden missed"})
        self.assertEqual(self.owed(made("doubted")), [])

    def test_a_first_void_is_owed_and_a_second_or_a_remade_one_is_not(self):
        self.slot("first", void=["host failed"], bundle=False)
        self.slot("twice", void=["a", "b"], bundle=False)
        self.slot("remade", void=["host failed"], answers={})  # its remake is kept, unsettled: never owed again
        self.assertEqual(self.owed(made("first", "void"), made("twice", "empty"), made("remade", "kept")),
                         [("first", "void: host failed")])

    def test_a_slot_remade_once_for_any_reason_is_never_owed_again(self):
        marked = self.slot("marked", answers={})
        runs.mark_unsettled(marked, "earlier")
        unloaded = self.slot("unloaded", answers={})
        (unloaded / runs.UNLOADED).write_text(json.dumps({"reasons": ["no load"]}))
        self.assertEqual(self.owed(made("marked"), made("unloaded"), made("gone", "not loaded")), [])

    def test_a_trigger_run_is_never_owed_and_an_extra_run_is(self):
        self.slot("trig", checks=())
        self.slot("extra", answers={}, checks=(PASS, None, None))
        self.assertEqual(self.owed(made("trig", case="t1"), passes=[made("extra", number=4)]),
                         [("extra", "its own page left q2 unanswered")])

    def test_the_gate_marks_only_an_unsettled_slot_and_returns_every_owed_one(self):
        self.slot("open", answers={})
        self.slot("first", void=["host failed"], bundle=False)
        (self.tmp / "attempts").mkdir()
        (self.tmp / "attempts" / "a.json").write_text(json.dumps({"gates": [
            {"gate": "run", "outcome": [made("open"), made("first", "void")]},
            {"gate": "grade", "outcome": {"goldens": {}, "runs": []}}]}))
        r = SimpleNamespace(folder=self.tmp, attempt="a", cases=CASES)
        with mock.patch.object(runs.evidence, "load"):
            found = remakes.remakes_gate(r)
        self.assertEqual([(f["key"], f["why"]) for f in found], [("open", "its own page left q2 unanswered"),
                                                                 ("first", "void: host failed")])
        self.assertEqual(runs.unsettled(self.tmp / "runs" / "open"), 1)
        self.assertFalse((self.tmp / "runs" / "first" / runs.UNSETTLED).exists())
        runs.mark_unsettled(self.tmp / "runs" / "open", "again")  # a marked slot keeps its first marker
        self.assertEqual(json.loads((self.tmp / "runs" / "open" / runs.UNSETTLED).read_text())["reasons"],
                         ["its own page left q2 unanswered"])


def attempt(names, ended=endings.PASSED, passed=True, owing=()):
    found = [{"gate": name, "passed": passed or name != "label", "outcome": list(owing) if name == remakes.GATE
              else {}} for name in names]
    return {"gates": found, **({"ended": {"reason": ended}} if ended else {})}


class Final(unittest.TestCase):
    NAMES = [name for name, _ in gates.GATES]

    def test_the_remakes_gate_is_last_and_a_trial_and_a_relabel_have_none(self):
        self.assertEqual(self.NAMES[-2:], ["label", remakes.GATE])
        self.assertNotIn(remakes.GATE, [name for name, _ in gates.TRIAL_GATES])
        self.assertNotIn(remakes.GATE, [name for name, _ in relabel.GATES])

    def test_only_a_whole_attempt_that_owes_nothing_is_the_rounds_result(self):
        old = [name for name in self.NAMES if name != remakes.GATE]  # labelled before remakes, or a relabel
        trial = [name for name, _ in gates.TRIAL_GATES]
        now, before = "000002", "20261118T120000"  # a numbered attempt, and one from before attempts wrote why
        self.assertTrue(remakes.final(attempt(self.NAMES), now))
        self.assertTrue(remakes.final(attempt(old), now))
        self.assertFalse(remakes.final(attempt(self.NAMES, owing=[{"key": "k"}]), now))
        self.assertFalse(remakes.final(attempt(trial), now))
        self.assertFalse(remakes.final(attempt(self.NAMES, passed=False), now))
        self.assertFalse(remakes.final(attempt(self.NAMES[:-1], ended="stopped at the remakes gate: x"), now))
        self.assertFalse(remakes.final(attempt(self.NAMES, ended=None), now))  # cut short: no reason written
        self.assertFalse(remakes.final(attempt(self.NAMES[:-1], ended=None), now))  # killed in its remakes gate
        self.assertTrue(remakes.final(attempt(old, ended=None), before))  # its record never said why
        self.assertFalse(remakes.final(attempt(old[:-1], ended=None), before))  # one cut before its label gate


class Finished(TempCase):
    def test_results_and_a_relabel_copy_take_only_the_rounds_result(self):
        folder = self.tmp / "store" / "r1"
        (folder / "attempts").mkdir(parents=True)
        (folder / "labels").mkdir()
        (folder / "labels" / "000001.json").write_text("{}")
        names = [name for name, _ in gates.GATES]
        (folder / "attempts" / "000001.json").write_text(json.dumps(attempt(names, owing=[{"key": "k"}])))
        with self.assertRaisesRegex(results.ResultsError, "or it owes a remake"):
            results.finished(folder)
        with mock.patch.object(relabel.kit, "store_folder", side_effect=lambda store, repo: store), \
                self.assertRaisesRegex(relabel.RelabelError, "or it owes a remake"):
            relabel.copy(self.tmp / "store", "r1", "000001", self.tmp / "copy")
        done = attempt(names)
        done["gates"][names.index("run")]["outcome"] = [made("k1", "kept")]
        killed = attempt(names[:-1], ended=None)  # killed in its remakes gate: its record never said why
        (folder / "attempts" / "000002.json").write_text(json.dumps(killed))
        (folder / "labels" / "000002.json").write_text("{}")
        with self.assertRaisesRegex(results.ResultsError, "or it owes a remake"):
            results.finished(folder)
        for spelled in ("000002", "./000002"):
            with mock.patch.object(relabel.kit, "store_folder", side_effect=lambda store, repo: store), \
                    self.assertRaisesRegex(relabel.RelabelError, "or it owes a remake"):
                relabel.copy(self.tmp / "store", "r1", spelled, self.tmp / "copy")
        (folder / "attempts" / "000002.json").write_text(json.dumps(done))
        self.assertEqual(results.finished(folder)[0].name, "000002.json")
        aside = folder / "runs" / "k1" / runs.UNSETTLED_RUNS / "0"
        (aside / runs.BUNDLE).mkdir(parents=True)
        for path in (aside / "grade.json", aside / "checks.json", folder / "runs" / "k1" / "checks.json",
                     folder / "manifest.json", folder / "labels" / "000002.json"):
            path.write_text("{}")
        (folder / "drift").mkdir()
        with mock.patch.object(relabel.kit, "store_folder", side_effect=lambda store, repo: store):
            new = relabel.copy(self.tmp / "store", "r1", "000002", self.tmp / "copy")
        copied = sorted(p.relative_to(new / "runs").as_posix() for p in (new / "runs").rglob("*"))
        self.assertEqual(copied, ["k1", "k1/unsettled", "k1/unsettled/0", "k1/unsettled/0/bundle",
                                  "k1/unsettled/0/checks.json"])  # its own grades and checks only: no kept grade


class NextAttempt(Gated):
    def test_an_attempt_that_owes_a_remake_starts_the_next_with_the_same_seed_and_returns_it(self):
        self.planned()
        seeds, owing = [], [[{"key": "k1"}], []]
        steps = (("probe", lambda r: seeds.append(r.seed) or {}), (remakes.GATE, lambda r: owing.pop(0)))
        last = gates.run(self.store, "r1", repo=self.repo, adapters=self.repo / "adapters", gates=steps)  # no seed
        found = sorted((self.store / "r1" / "attempts").glob("*.json"))
        self.assertEqual(len(found), 2)
        first = json.loads(found[0].read_text())
        self.assertEqual(first["ended"]["reason"], endings.PASSED)
        self.assertEqual(remakes.owing(first), [{"key": "k1"}])
        self.assertEqual(len(seeds), 2)
        self.assertEqual(seeds[0], seeds[1])  # drawn once, by the first attempt
        self.assertEqual(last["gates"][-1]["outcome"], [])
        self.assertEqual(json.loads(found[1].read_text())["gates"], last["gates"])

    def test_a_gate_list_with_nothing_owed_runs_one_attempt(self):
        self.planned()
        self.go((("probe", lambda r: {}), (remakes.GATE, lambda r: [])))
        self.assertEqual(len(list((self.store / "r1" / "attempts").glob("*.json"))), 1)


class RelabelRuns(TempCase):
    def test_a_relabels_run_gate_reads_a_marked_slot_and_never_runs_it(self):
        slot = self.tmp / "store" / "r1" / "runs" / "k1"
        (slot / runs.BUNDLE).mkdir(parents=True)
        runs.mark_unsettled(slot, "its own page left q2 unanswered")
        (slot.parent.parent / relabel.SOURCE).write_text(json.dumps({"run": [made("k1", "kept")]}))
        r = SimpleNamespace(folder=slot.parent.parent, runs=[])
        with mock.patch.object(runs, "run", side_effect=AssertionError("a relabel never runs a slot")), \
                mock.patch.object(runs.evidence, "load"):
            relabel.found_gate(r)
        self.assertTrue((slot / runs.BUNDLE).is_dir())
        self.assertFalse((slot / runs.UNSETTLED_RUNS).exists())


if __name__ == "__main__":
    unittest.main()
