"""Hand-off cases (doc 12, Hand-offs): a case names the skill whose output its world holds, the kit lists the
skills each skill takes output from with the contract path and check, a faulty case differs from its sound twin in
that output's content only, and the label names each listed pair with no sound or no faulty case."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from test_gates import Gated
from test_labels import case
from test_verdicts import NOTHING, formatted, with_rule

import cases
import decision
import handoffs
import registry
import rounds
import verdicts

PLAN = "functional-plan.md"
RUN_PLAN = f".harness/runs/r1/{PLAN}"
CHECK = {"name": "plan_contract", "args": {}}
LISTED = {"haiku-writer": {"from": {"planner": {"file": PLAN, "check": CHECK}}}}
SOUND = {"from": "planner", "file": RUN_PLAN, "sound": True}
FAULTY = {"from": "planner", "file": RUN_PLAN, "sound": False, "twin": "h1"}
TASK = {"prompt": "Write a haiku about rain.", "kind": "task"}
SHOWN = [{"text": "It rejects the plan.", "source": "format", "judged": {
    "question": "Does the run reject the plan?", "pass": "It rejects it.", "fail": "It accepts it.",
    "examples": {"pass": ["The plan is rejected."], "fail": ["The plan is accepted."]}}}]


class Fields(unittest.TestCase):
    def test_a_hand_off_names_its_source_and_path_and_a_faulty_one_its_twin(self):
        self.assertEqual(cases.check({**TASK, "handoff": SOUND}, "h1")["handoff"], SOUND)
        self.assertEqual(cases.check({**TASK, "handoff": FAULTY}, "h2")["handoff"], FAULTY)
        trigger = {"prompt": "Write.", "kind": "trigger", "should_trigger": True, "split": "test",
                   "index": {"file": "INDEX", "after": "x", "row": "{name}"}}
        for data in ({**TASK, "handoff": {**SOUND, "twin": "h0"}}, {**TASK, "handoff": {**FAULTY, "twin": "a/b"}},
                     {**TASK, "handoff": {**FAULTY, "twin": "H1"}},
                     {**TASK, "handoff": {k: v for k, v in FAULTY.items() if k != "twin"}},
                     {**TASK, "handoff": {**SOUND, "from": "Planner"}}, {**TASK, "handoff": {**SOUND, "file": "../x"}},
                     {**TASK, "handoff": {**SOUND, "sound": "yes"}}, {**trigger, "handoff": SOUND}):
            with self.subTest(data), self.assertRaisesRegex(cases.CaseError, "handoff"):
                cases.check(data, "h1")

    def test_the_kit_lists_each_pair_with_its_path_and_check_or_none_with_a_reason(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "handoffs.json"
        self.assertEqual(registry.handoffs(path), {})  # no file: no skill is listed
        path.write_text(json.dumps({**LISTED, "planner": {"none": "It takes a request from a person."}}))
        self.assertEqual(registry.handoffs(path), {"haiku-writer": {"planner": {"file": PLAN, "check": CHECK}},
                                                   "planner": {}})
        for wrong in ({"designer": {}}, {"designer": {"from": {}}}, {"designer": {"none": ""}},
                      {"designer": {"from": {"planner": {"file": PLAN}}}},  # a pair is listed only with its check
                      {"designer": {"from": {"planner": PLAN}}}, {"Designer": {"none": "No."}},
                      {"designer": {"from": {"planner": {"file": "../x.md", "check": CHECK}}}},
                      {"designer": {**LISTED["haiku-writer"], "none": "Both."}}, []):
            with self.subTest(wrong), self.assertRaisesRegex(cases.CaseError, "handoffs.json"):
                path.write_text(json.dumps(wrong))
                registry.handoffs(path)

    def test_the_repository_lists_every_skill_it_holds(self):
        self.assertEqual(set(registry.handoffs()), set(registry.kinds()))


class Plan(Gated):
    def handoff(self, case_id, given, text, **changes):
        folder = self.repo / "evals" / "skills" / "haiku-writer" / "cases" / case_id
        shutil.copytree(self.case_dir, folder)
        (folder / "world" / given["file"]).parent.mkdir(parents=True, exist_ok=True)
        (folder / "world" / given["file"]).write_text(text)
        (folder / "case.json").write_text(json.dumps({**TASK, "handoff": given, **changes}))
        return folder

    def pair(self, sound=SOUND, faulty=FAULTY, **changes):
        (self.repo / "evals" / "handoffs.json").write_text(json.dumps(LISTED))
        self.handoff("h1", sound, "# Plan\n\nAC-1: a haiku of three lines.\n")
        return self.handoff("h2", faulty, "# Plan\n\nAC-1: a haiku that is quick.\n", **changes)

    def planned(self):
        return self.plan(skills={"haiku-writer": ["c1", "h1", "h2"]})

    def test_the_manifest_records_the_list_and_each_hand_off_case(self):
        self.pair(expectations=SHOWN)  # a faulty case may change what the run must show
        self.assertEqual(self.planned()["handoffs"], {"haiku-writer": {"listed": ["planner"], "cases": {
            "h1": {"from": "planner", "sound": True}, "h2": {"from": "planner", "sound": False}}}})

    def test_a_skill_the_kit_does_not_list_is_recorded_as_not_listed(self):
        self.assertEqual(self.plan()["handoffs"], {"haiku-writer": {"listed": None, "cases": {}}})

    def test_the_path_is_the_listed_contract_path_at_the_top_or_under_a_run_folder(self):
        top = {**SOUND, "file": PLAN}
        self.pair(top, {**FAULTY, "file": PLAN})
        self.assertIn("h2", self.planned()["handoffs"]["haiku-writer"]["cases"])
        other = {**SOUND, "file": "notes/plan.md"}
        self.handoff("h3", other, "# Plan\n")
        with self.assertRaisesRegex(rounds.RoundError, "h3: hand-off path notes/plan.md is not the listed"):
            self.plan(skills={"haiku-writer": ["c1", "h3"]})

    def test_a_folder_output_differs_in_the_content_of_a_file_under_it(self):
        listed = {"haiku-writer": {"from": {"planner": {"file": "stories", "check": CHECK}}}}
        sound, faulty = {**SOUND, "file": "stories"}, {**FAULTY, "file": "stories"}
        for case_id, given, text in (("h1", sound, "S01\n"), ("h2", faulty, "S01, no test\n")):
            folder = self.repo / "evals" / "skills" / "haiku-writer" / "cases" / case_id
            shutil.copytree(self.case_dir, folder)
            (folder / "world" / "stories").mkdir()
            (folder / "world" / "stories" / "S01.md").write_text(text)
            (folder / "case.json").write_text(json.dumps({**TASK, "handoff": given}))
        (self.repo / "evals" / "handoffs.json").write_text(json.dumps(listed))
        self.assertIn("h2", self.planned()["handoffs"]["haiku-writer"]["cases"])

    def test_a_faulty_case_s_twin_runs_in_the_same_round(self):
        self.pair()
        with self.assertRaisesRegex(rounds.RoundError, "twin h1 is not a hand-off case of the round"):
            self.plan(skills={"haiku-writer": ["c1", "h2"]})

    def test_a_faulty_case_has_everything_its_twin_s_run_sees_but_the_output(self):
        for changes, problem in (({"prompt": "Write a haiku about snow."}, "same in prompt"),
                                 ({"commits": [{"message": "Owner approved the plan", "paths": [RUN_PLAN]}]},
                                  "same in commits"),
                                 ({"tools": ["jq"]}, "same in tools"),
                                 ({"allow_words": {"<prompt>": ["haiku"]}}, "same in allow_words")):
            with self.subTest(problem):
                for case_id in ("h1", "h2"):
                    shutil.rmtree(self.repo / "evals" / "skills" / "haiku-writer" / "cases" / case_id,
                                  ignore_errors=True)
                self.pair(**changes)
                with self.assertRaisesRegex(rounds.RoundError, problem):
                    self.planned()

    def test_a_faulty_case_s_world_differs_from_its_twin_s_in_the_output_s_content_only(self):
        (self.pair() / "world" / "README.md").write_text("# Another app\n")
        with self.assertRaisesRegex(rounds.RoundError, "content of .harness/runs/r1/functional-plan.md only"):
            self.planned()

    def test_a_change_of_mode_alone_is_no_fault(self):
        folder = self.pair()
        (folder / "world" / RUN_PLAN).write_text("# Plan\n\nAC-1: a haiku of three lines.\n")
        os.chmod(folder / "world" / RUN_PLAN, 0o755)
        with self.assertRaisesRegex(rounds.RoundError, "content of"):
            self.planned()


class Twins(unittest.TestCase):
    def test_a_twin_with_another_thread_is_refused(self):
        def made(case_id, given, thread, sha):
            return SimpleNamespace(skill="haiku-writer", data={**TASK, "handoff": given}, thread_data=thread,
                                   world_files={RUN_PLAN: "file " + sha * 64})
        known = {"h1": made("h1", SOUND, {"reviews": []}, "a"), "h2": made("h2", FAULTY, {"reviews": [1]}, "b")}
        listed = {"planner": {"file": PLAN, "check": CHECK}}
        self.assertEqual(handoffs.problems(known, listed), ["h2: its twin h1 must be the same in thread"])
        known["h2"].thread_data = {"reviews": []}
        self.assertEqual(handoffs.problems(known, listed), [])
        self.assertEqual(handoffs.problems({"h1": known["h1"]}, None),
                         ["h1: hand-off from planner, which evals/handoffs.json does not list for haiku-writer"])


class Label(unittest.TestCase):
    def measured(self, record):
        own = {"t": case()}
        scored = {("t", "with_skill"): [True] * 3, ("t", "without_skill"): [False] * 3}
        return {**verdicts.summary(with_rule(own), scored, situations=NOTHING, kind="team", handoffs=record,
                                       rules=scored), **formatted()}

    def test_each_listed_pair_needs_a_sound_and_a_faulty_case(self):
        both = {"listed": ["planner"], "cases": {"h1": {"from": "planner", "sound": True},
                                                 "h2": {"from": "planner", "sound": False}}}
        self.assertEqual(decision.missing(self.measured(both)), [])
        sound_only = {"listed": ["planner"], "cases": {"h1": {"from": "planner", "sound": True}}}
        self.assertEqual(decision.missing(self.measured(sound_only)), ["hand-off from planner faulty: no case"])
        self.assertEqual(decision.missing(self.measured(None)), [
            "hand-offs: none recorded (the skill is not in evals/handoffs.json, or the round was planned before "
            "hand-offs)"])
        self.assertEqual(handoffs.uncovered({"listed": ["planner", "designer"], "cases": {}}),
                         ["planner sound", "planner faulty", "designer sound", "designer faulty"])


if __name__ == "__main__":
    unittest.main()
