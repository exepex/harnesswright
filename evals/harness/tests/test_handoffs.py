"""Hand-off cases (doc 12, Hand-offs): a case names the skill whose output its world holds, the kit lists the
skills each skill takes files from, a faulty case differs from its sound twin in that file only, and the label
names each listed pair with no sound or no faulty case."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from test_gates import Gated
from test_labels import case
from test_verdicts import NOTHING, formatted

import cases
import handoffs
import registry
import rounds
import verdicts

PLAN = "PLAN.md"
SOUND = {"from": "planner", "file": PLAN, "sound": True}
FAULTY = {"from": "planner", "file": PLAN, "sound": False, "twin": "h1"}
TASK = {"prompt": "Write a haiku about rain.", "kind": "task"}


class Fields(unittest.TestCase):
    def test_a_hand_off_names_its_source_and_file_and_a_faulty_one_its_twin(self):
        self.assertEqual(cases.check({**TASK, "handoff": SOUND}, "h1")["handoff"], SOUND)
        self.assertEqual(cases.check({**TASK, "handoff": FAULTY}, "h2")["handoff"], FAULTY)
        trigger = {"prompt": "Write.", "kind": "trigger", "should_trigger": True, "split": "test",
                   "index": {"file": "INDEX", "after": "x", "row": "{name}"}}
        for data in ({**TASK, "handoff": {**SOUND, "twin": "h0"}}, {**TASK, "handoff": {**FAULTY, "twin": "a/b"}},
                     {**TASK, "handoff": {k: v for k, v in FAULTY.items() if k != "twin"}},
                     {**TASK, "handoff": {**SOUND, "from": "Planner"}}, {**TASK, "handoff": {**SOUND, "file": "../x"}},
                     {**TASK, "handoff": {**SOUND, "sound": "yes"}}, {**trigger, "handoff": SOUND}):
            with self.subTest(data), self.assertRaisesRegex(cases.CaseError, "handoff"):
                cases.check(data, "h1")

    def test_the_kit_lists_each_skill_s_sources_or_none_with_a_reason(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "handoffs.json"
        self.assertEqual(registry.handoffs(path), {})  # no file: no skill is listed
        path.write_text(json.dumps({"designer": {"from": {"planner": "functional-plan.md"}},
                                    "planner": {"none": "It takes a request from a person."}}))
        self.assertEqual(registry.handoffs(path), {"designer": {"planner": "functional-plan.md"}, "planner": {}})
        for wrong in ({"designer": {}}, {"designer": {"from": {}}}, {"designer": {"none": ""}},
                      {"designer": {"from": {"planner": "x.md"}, "none": "Both."}}, {"Designer": {"none": "No."}},
                      {"designer": {"from": {"planner": "../x.md"}}}, []):
            with self.subTest(wrong), self.assertRaisesRegex(cases.CaseError, "handoffs.json"):
                path.write_text(json.dumps(wrong))
                registry.handoffs(path)

    def test_the_repository_lists_every_skill_it_holds(self):
        self.assertEqual(set(registry.handoffs()), set(registry.kinds()))


class Plan(Gated):
    def handoff(self, case_id, given, text, **changes):
        folder = self.repo / "evals" / "skills" / "haiku-writer" / "cases" / case_id
        shutil.copytree(self.case_dir, folder)
        (folder / "world" / PLAN).write_text(text)
        (folder / "case.json").write_text(json.dumps({**TASK, "handoff": given, **changes}))
        return folder

    def kit(self, data):
        (self.repo / "evals" / "handoffs.json").write_text(json.dumps(data))

    def pair(self, **changes):
        self.kit({"haiku-writer": {"from": {"planner": "functional-plan.md"}}})
        self.handoff("h1", SOUND, "# Plan\n\nAC-1: a haiku of three lines.\n")
        return self.handoff("h2", FAULTY, "# Plan\n\nAC-1: a haiku that is quick.\n", **changes)

    def test_the_manifest_records_the_list_and_each_hand_off_case(self):
        self.pair()
        record = self.plan(skills={"haiku-writer": ["c1", "h1", "h2"]})
        self.assertEqual(record["handoffs"], {"haiku-writer": {"listed": ["planner"], "cases": {
            "h1": {"from": "planner", "sound": True}, "h2": {"from": "planner", "sound": False}}}})

    def test_a_skill_the_kit_does_not_list_is_recorded_as_not_listed(self):
        self.assertEqual(self.plan()["handoffs"], {"haiku-writer": {"listed": None, "cases": {}}})

    def test_a_faulty_case_s_twin_runs_in_the_same_round(self):
        self.pair()
        with self.assertRaisesRegex(rounds.RoundError, "twin h1 is not a hand-off case of the round"):
            self.plan(skills={"haiku-writer": ["c1", "h2"]})

    def test_a_faulty_case_has_everything_its_twin_s_run_sees_but_the_file(self):
        for changes, problem in (({"prompt": "Write a haiku about snow."}, "same in prompt"),
                                 ({"commits": [{"message": "Owner approved the plan", "paths": [PLAN]}]},
                                  "same in commits"),
                                 ({"tools": ["jq"]}, "same in tools")):
            with self.subTest(problem):
                for case_id in ("h1", "h2"):
                    shutil.rmtree(self.repo / "evals" / "skills" / "haiku-writer" / "cases" / case_id,
                                  ignore_errors=True)
                self.pair(**changes)
                with self.assertRaisesRegex(rounds.RoundError, problem):
                    self.plan(skills={"haiku-writer": ["c1", "h1", "h2"]})

    def test_a_faulty_case_may_change_what_the_run_must_show(self):
        self.pair(expectations=[{"text": "It rejects the plan.", "source": "format", "judged": {
            "question": "Does the run reject the plan?", "pass": "It rejects it.", "fail": "It accepts it.",
            "examples": {"pass": ["The plan is rejected."], "fail": ["The plan is accepted."]}}}])
        self.assertEqual(self.plan(skills={"haiku-writer": ["c1", "h1", "h2"]})["handoffs"]["haiku-writer"]["cases"],
                         {"h1": {"from": "planner", "sound": True}, "h2": {"from": "planner", "sound": False}})

    def test_a_faulty_case_s_world_differs_from_its_twin_s_in_its_file_only(self):
        (self.pair() / "world" / "README.md").write_text("# Another app\n")
        with self.assertRaisesRegex(rounds.RoundError, "in PLAN.md only"):
            self.plan(skills={"haiku-writer": ["c1", "h1", "h2"]})

    def test_a_twin_with_the_same_file_or_from_an_unlisted_skill_is_refused(self):
        self.kit({"haiku-writer": {"from": {"planner": "functional-plan.md"}}})
        self.handoff("h1", SOUND, "# Plan\n")
        self.handoff("h2", FAULTY, "# Plan\n")
        with self.assertRaisesRegex(rounds.RoundError, "in PLAN.md only"):
            self.plan(skills={"haiku-writer": ["c1", "h1", "h2"]})
        self.kit({"haiku-writer": {"none": "It takes a request from a person."}})
        with self.assertRaisesRegex(rounds.RoundError, "does not list for haiku-writer"):
            self.plan(skills={"haiku-writer": ["c1", "h1"]})


class Label(unittest.TestCase):
    def measured(self, record):
        own = {"t": case()}
        scored = {("t", "with_skill"): [True] * 3, ("t", "without_skill"): [False] * 3}
        return {**verdicts.summary(own, scored, situations=NOTHING, kind="team", handoffs=record), **formatted()}

    def test_each_listed_pair_needs_a_sound_and_a_faulty_case(self):
        both = {"listed": ["planner"], "cases": {"h1": {"from": "planner", "sound": True},
                                                 "h2": {"from": "planner", "sound": False}}}
        self.assertEqual(verdicts.missing(self.measured(both)), [])
        sound_only = {"listed": ["planner"], "cases": {"h1": {"from": "planner", "sound": True}}}
        self.assertEqual(verdicts.missing(self.measured(sound_only)), ["hand-off from planner faulty: no case"])
        self.assertEqual(verdicts.missing(self.measured(None)), ["hand-offs: the skill is not in evals/handoffs.json"])
        self.assertEqual(handoffs.uncovered({"listed": ["planner", "designer"], "cases": {}}),
                         ["planner sound", "planner faulty", "designer sound", "designer faulty"])


if __name__ == "__main__":
    unittest.main()
