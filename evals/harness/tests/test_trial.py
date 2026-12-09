"""The trial of new task cases (doc 12, Trial): a plan that says `"trial": true` runs task cases without the skill
only, through the gates that make and grade runs, with no goldens, and gives the graders' agreement per question."""

import json
import shutil
from types import SimpleNamespace
from unittest import mock

from test_grades import HELLO, POND, Pages, answering, pond
from test_runs import Round

import arms
import gates
import grades
import rounds
import versions


class Plans(Round):
    def other(self, case="task"):
        """A case of limerick-writer, a skill with no folder yet, of the kind `case`."""
        folder = self.repo / "evals" / "skills" / "limerick-writer" / "cases" / "l1"
        shutil.copytree(self.case_dir, folder, dirs_exist_ok=True)
        fields = {"should_trigger": True, "split": "test", "index": {
            "file": "AGENTS.md", "after": "|---|---|---|", "row": "| {name} | [{path}]({path}) | {description} |"}}
        (folder / "world" / "AGENTS.md").write_text("| Skill | Path | Use when |\n|---|---|---|\n")
        (folder / "case.json").write_text(json.dumps({"prompt": "Write a limerick.", "kind": case,
                                                      **(fields if case == "trigger" else {})}))
        return {"limerick-writer": ["l1"]}

    def test_a_trial_plan_runs_without_the_skill_needs_no_fault_case_and_reads_no_versions(self):
        with mock.patch.object(versions, "verified", side_effect=AssertionError("read")), \
                mock.patch.object(versions, "ordered", side_effect=AssertionError("read")):
            record = self.plan(3, trial=True, skills=self.other())
        self.assertIs(record["trial"], True)
        self.assertNotIn("fault_case", record)
        case = SimpleNamespace(skill="limerick-writer", id="l1", kind="task")
        self.assertEqual(arms.of(record, case), (arms.WITHOUT,))
        self.assertNotIn("trial", self.plan(3))  # a round's manifest is as it was

    def test_a_trial_plan_is_refused_with_each_reason(self):
        goldens = self.repo / "evals" / "goldens" / "haiku-writer" / "c1"
        goldens.mkdir(parents=True)
        (goldens / "no.json").write_text("{}\n")
        wrong = {"previous": {"previous": {"haiku-writer": "a" * 40}}, "fault_case": {"fault_case": {
            "skill": "haiku-writer", "case": "c1"}}, "extra runs": {"extra_runs": 3}, "has goldens": {}}
        for reason, fields in wrong.items():
            with self.subTest(reason=reason), self.assertRaisesRegex(rounds.RoundError, reason):
                self.plan(3, trial=True, **fields)
        with self.assertRaisesRegex(rounds.RoundError, "a trial has 3 runs, not 2"):
            self.plan(2, trial=True)
        shutil.rmtree(goldens.parent)
        with self.assertRaisesRegex(rounds.RoundError, "limerick-writer/l1 is not a task case"):
            self.plan(3, trial=True, skills=self.other("trigger"))
        with mock.patch("registry.kinds", return_value={"haiku-writer": "internal"}), \
                self.assertRaisesRegex(rounds.RoundError, "haiku-writer is internal"):
            self.plan(3, trial=True)

    def test_only_round_trial_runs_a_trial_plan(self):
        for command, record in (("plan", {"round": "r1", "trial": True}), ("trial", {"round": "r1"})):
            with self.subTest(command=command), mock.patch.object(rounds, "plan", return_value=record), \
                    mock.patch.object(rounds, "write") as wrote, mock.patch("sys.stderr"):
                self.assertEqual(rounds.main([command, "p.json", "--store", str(self.tmp / "store")]), 1)
                wrote.assert_not_called()


class Trials(Pages):
    def setUp(self):
        super().setUp()
        shutil.rmtree(self.goldens)  # a trial comes before the case's goldens

    def trialled(self, poems, grade):
        record = self.plan(3, trial=True)
        rounds.write(record, self.store, self.repo)
        steps = [(name, self.ran(poems) if name == "run" else step) for name, step in gates.TRIAL_GATES
                 if name not in ("lint", "probe")]
        with mock.patch.object(gates, "TRIAL_GATES", tuple(steps)):  # the gates the manifest's trial flag picks
            return gates.run(self.store, "r1", repo=self.repo, adapters=self.repo / "adapters", seed=7, grade=grade)

    def test_the_trial_gate_gives_the_graders_agreement_on_questions_no_golden_trusts(self):
        attempt = self.trialled([POND, HELLO, POND], answering(pond))
        self.assertEqual([g["gate"] for g in attempt["gates"]], ["run", "check", "grade", "trial"])
        self.assertEqual([run["untrusted"] for run in attempt["gates"][2]["outcome"]["runs"]], [["q2", "q4"]] * 3)
        found = attempt["gates"][3]["outcome"]
        self.assertEqual(found["questions"]["haiku-writer/c1 q2"]["agreement"], {"rate": 1.0, "agreed": 3, "pages": 3})
        self.assertEqual(found["rewrite"], [])

    def test_a_question_the_graders_split_on_is_named_for_rewriting(self):
        said = iter(["yes", "no"] * 20)  # the two graders of every page split, and so does the tie-breaker's pick

        def split(adapter, page, asked, **options):
            answer = next(said)
            return answering(lambda _: answer)(adapter, page, asked, **options)

        found = self.trialled([POND, POND, POND], split)["gates"][3]["outcome"]
        self.assertEqual(found["questions"]["haiku-writer/c1 q2"]["agreement"]["rate"], 0.0)
        self.assertIn("haiku-writer/c1 q2", found["rewrite"])

    def test_a_round_still_goes_through_every_gate_of_a_round(self):
        self.planned()
        with mock.patch.object(gates, "GATES", (("a", lambda r: {}),)), \
                mock.patch.object(gates, "TRIAL_GATES", (("t", lambda r: {}),)):
            attempt = self.go(None)
        self.assertEqual([g["gate"] for g in attempt["gates"]], ["a"])
        self.assertEqual(gates.TRIAL_GATES, (("lint", gates.lint_gate), ("probe", gates.probe_gate),
                                             ("run", gates.run_gate), ("check", gates.check_gate),
                                             ("grade", grades.grade_gate), ("trial", gates.trial_gate)))
