"""A relabel grades a labelled round's stored runs again in a copy of the round, making no run."""

import json
import os
import shutil
import subprocess
import sys
import unittest
from unittest import mock

import test_labels
from test_gates import Gated
from test_runs import DRIFT, VERSION

from test_grades import HELLO, POND, wrote

import cases
import endings
import evidence
import gates
import goldens
import grades
import pregates
import relabel
import rounds
import runs
import setups
import sources
from cases import REPO

LABELLED = {"gate": "label", "passed": True, "outcome": {}}  # a finished attempt's label gate (`remakes.final`)


class Copied(Gated):
    """A planned round whose one labelled attempt kept one run and voided another, its plan naming `FAULT`."""

    FAULT = None

    def setUp(self):
        super().setUp()
        shutil.copytree(self.case_dir, self.case_dir.with_name("c2"))
        self.record = self.plan(2, **({"fault_case": self.FAULT} if self.FAULT else {}))
        rounds.write(self.record, self.store, self.repo)
        old = self.store / "r1"
        case = gates.Round(self.record, self.store, self.repo, self.repo / "adapters").cases[("haiku-writer", "c1")]
        record, blobs = goldens.bundle(goldens.Golden("run", wrote(POND)), case, rounds.adapter(
            "fakehost", self.repo / "adapters"), self.tmp / "made", DRIFT, "fakehost 1.0", "m", self.repo / "skills")
        evidence.store(record, blobs, old / "runs" / "k1" / runs.BUNDLE)
        made = [{"key": "k1", "skill": "haiku-writer", "case": "c1", "arm": "with_skill", "number": 1,
                 "host": "fakehost", "status": "kept"}, {"key": "k2", "skill": "haiku-writer", "case": "c1",
                                                          "arm": "without_skill", "number": 1, "host": "fakehost",
                                                          "status": "void"}]
        (old / "runs" / "k1" / "checks.json").write_text("{}")
        for path, data in {"attempts/a.json": {"gates": [{"gate": "run", "passed": True, "outcome": made}, LABELLED],
                                              "ended": {"reason": endings.PASSED}},
                           "labels/a.json": {}, "drift/fakehost.json": DRIFT, "kept-grades/k1.json": {},
                           "grades/a/runs/k1.json": {}, "runs/k2/void.json": {"reasons": ["refused"]},
                           "runs/k1/backstop.json": {"short": []},
                           "runs/k1/not-loaded.json": {"reasons": ["x"]}}.items():
            (old / path).parent.mkdir(parents=True, exist_ok=True)
            (old / path).write_text(json.dumps(data))
        self.made, self.copy = made, self.tmp / "copy"

    def round(self):
        """The copy's round as its gates see it, with one host that passed its probes, and no fault catalogue."""
        r = gates.Round(self.record, self.copy, self.repo, self.repo / "adapters", version=lambda m, **c: VERSION)
        r.hosts["fakehost"] = {"drift": DRIFT}
        self.enterContext(mock.patch.object(pregates.faults, "load", return_value=[]))  # the catalogue is not tested
        return r

    def commit_all(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "later")


class Relabel(Copied):
    """A round whose plan names no fault case, as claims-writer-11's does not."""

    def test_a_copy_holds_the_runs_and_nothing_graded_and_is_made_once(self):
        new = relabel.copy(self.store, "r1", "a", self.copy, self.repo)
        found = sorted(str(p.relative_to(new)) for p in new.rglob("*") if p.is_file())
        self.assertEqual([p for p in found if not p.startswith("runs/k1/bundle/")],
                         ["drift/fakehost.json", "manifest.json", relabel.SOURCE, "runs/k1/backstop.json",
                          "runs/k1/not-loaded.json", "runs/k2/void.json"])  # every slot as it was, but its checks
        self.assertEqual(json.loads((new / relabel.SOURCE).read_text())["run"], self.made)
        with self.assertRaisesRegex(relabel.RelabelError, "a new folder"):
            relabel.copy(self.store, "r1", "a", self.copy, self.repo)
        (self.store / "r1" / "labels" / "a.json").unlink()
        with self.assertRaisesRegex(relabel.RelabelError, "no labels"):
            relabel.copy(self.store, "r1", "a", self.tmp / "other", self.repo)

    def test_the_run_gate_finds_each_kept_run_and_makes_none(self):
        new = relabel.copy(self.store, "r1", "a", self.copy, self.repo)
        r = gates.Round(self.record, self.copy, self.repo, self.repo / "adapters")
        self.assertEqual(relabel.found_gate(r), self.made)
        self.assertEqual([m["bundle"] for m in r.runs], [str(new / "runs" / "k1" / runs.BUNDLE), None])
        (new / "runs" / "k1" / runs.BUNDLE / "bundle.json").unlink()
        with self.assertRaisesRegex(gates.Stop, "k1: its bundle is not in the store"):
            relabel.found_gate(gates.Round(self.record, self.copy, self.repo, self.repo / "adapters"))

    def test_a_later_commit_is_allowed_only_while_the_round_s_cases_and_skills_are_as_they_were(self):
        relabel.copy(self.store, "r1", "a", self.copy, self.repo)
        steps = (("kit check", relabel.same),)
        (self.repo / "NOTES.md").write_text("later\n")
        self.commit_all()
        with self.assertRaisesRegex(rounds.RoundError, "is not at round r1's commit"):
            gates.run(self.copy, "r1", self.repo, self.repo / "adapters", gates=steps)
        gates.run(self.copy, "r1", self.repo, self.repo / "adapters", gates=steps, at=sources.commit(self.repo))
        for path, text in (("evals/skills/haiku-writer/cases/c1/case.json", json.dumps({"prompt": "Write two.",
                                                                                         "kind": "task"})),
                           ("skills/haiku-writer/SKILL.md", "changed\n"),
                           ("evals/skills/haiku-writer/cases/c1/world/README.md", "changed\n")):
            (self.repo / path).write_text(text)
            self.commit_all()
            with self.assertRaisesRegex(rounds.RoundError, f"changed since the round's commit .*{path}"):
                gates.run(self.copy, "r1", self.repo, self.repo / "adapters", gates=steps,
                          at=sources.commit(self.repo))

    def test_a_round_with_no_fault_case_holds_its_own_cases_and_plants_on_one_of_them(self):
        relabel.copy(self.store, "r1", "a", self.copy, self.repo)
        r = self.round()
        self.assertEqual(relabel.fault_case(r), None)
        self.assertEqual([case.id for case in relabel.held(r)[0]], ["c1"])
        relabel.same(r)
        with mock.patch.object(pregates.faults.Setup, "of", side_effect=LookupError("planted")) as setup, \
                self.assertRaisesRegex(LookupError, "planted"):
            relabel.faults_gate(r)  # the round's own gate, which chooses among the round's cases
        self.assertEqual(setup.call_args.args[2].id, "c1")
        (self.case_dir.with_name("c2") / "world" / "README.md").write_text("changed\n")  # no case of the round
        self.commit_all()
        relabel.same(r)


class FaultCase(Copied):
    """A round whose faults are planted on `c2`, a case it does not run, as skill-designer-14's are."""

    FAULT = {"skill": "haiku-writer", "case": "c2"}

    def test_the_fault_case_is_held_to_the_one_check_of_a_relabel_s_cases(self):
        relabel.copy(self.store, "r1", "a", self.copy, self.repo)
        fault = self.case_dir.with_name("c2")
        (fault / "case.json").write_text(json.dumps({"prompt": "Write two.", "kind": "task"}))
        self.commit_all()
        r = self.round()
        self.assertEqual([case.id for case in relabel.held(r)[0]], ["c1", "c2"])
        with self.assertRaisesRegex(gates.Stop, "fault_case haiku-writer/c2 changed since the round was planned"):
            pregates.faults_gate(r)  # a round's own check is as it was
        with self.assertRaisesRegex(relabel.RelabelError, "c2/case.json"):
            relabel.same(r)
        with mock.patch.object(relabel, "GRADING_ONLY", ("prompt",)):  # a change in a grading-only field only
            relabel.same(r)
            with mock.patch.object(pregates.faults.Setup, "of", side_effect=LookupError("planted")), \
                    self.assertRaisesRegex(LookupError, "planted"):
                relabel.faults_gate(r)  # past the hash, to the planting
            self.assertEqual(json.loads((self.copy / "r1" / rounds.MANIFEST).read_text()), self.record)
            (fault / "world" / "README.md").write_text("changed\n")
            self.commit_all()
            with self.assertRaisesRegex(relabel.RelabelError, "c2/world/README.md"):
                relabel.same(r)  # any other change still stops


class Labelled(test_labels.Gate):
    """A relabel's kit check and label gate, around the round's own gates, under a kit other than the runs'."""

    def test_the_label_s_setups_name_the_kit_that_graded_the_runs_and_the_runs_kit_stays_recorded(self):
        record = self.planned()  # its commit holds the case and goldens as they are
        probe, run = self.stored([("with_skill", POND), ("without_skill", HELLO)])
        steps = (("kit check", relabel.kit_check), ("probe", probe), ("run", run), ("check", gates.check_gate),
                 ("grade", grades.grade_gate), ("label", relabel.label_gate))
        later = "a" * 64  # the kit a judge approved in the copy's store, its goldens or grader prompt changed
        with mock.patch.object(relabel.kit, "check", return_value=later):
            attempt = self.go(steps, grade=test_labels.done_or_pond)
        self.assertEqual(attempt["gates"][0]["outcome"], {"approved": later, "runs' kit": record["kit"],
                                                          "runs' commit": record["commit"]})
        [path] = (self.store / "r1" / "labels").iterdir()
        own, drift = {"c1": cases.Case(self.case_dir, "haiku-writer")}, {"fakehost": {"tools": {}, **DRIFT}}
        graded = setups.setup({**record, "kit": later}, "haiku-writer", own, drift)
        self.assertEqual(json.loads(path.read_text())["setups"], {"haiku-writer": graded})
        self.assertNotEqual(graded["fingerprint"], setups.setup(record, "haiku-writer", own, drift)["fingerprint"])
        self.assertEqual(json.loads((self.store / "r1" / rounds.MANIFEST).read_text()), record)  # never written


class Command(unittest.TestCase):
    def test_the_command_leaves_no_bytecode_in_the_kit(self):
        env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}  # as an operator runs it
        done = subprocess.run([sys.executable, "evals/harness/relabel.py", "--help"], cwd=REPO, env=env,
                              capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(sorted(REPO.glob("evals/harness/**/__pycache__")), [])


if __name__ == "__main__":
    unittest.main()
