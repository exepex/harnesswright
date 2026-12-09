"""The hand-off line (doc 11, Label): each pair the kit lists as taking a skill's output checks the skill's task
runs, and the label reports how many runs each accepts, outside every decided measure."""

import json

from test_grades import HELLO, POND, Pages

import gates
import handoffs
import rounds
import sources

POEM = {"file": "poem.md", "check": {"name": "file_state", "args": {"path": "poem.md", "state": "changed"}}}
NOTES = {"file": "README.md", "check": {"name": "file_state", "args": {"path": "README.md", "state": "changed"}}}


class Takers(Pages):
    def test_the_takers_of_each_planned_skill_are_read_from_the_kit(self):
        offered = {"limerick-writer": {"haiku-writer": POEM}, "pin-writer": {"other": POEM},
                   "ode-writer": {"haiku-writer": POEM, "other": POEM}}
        self.assertEqual(handoffs.takers(offered, ["haiku-writer"]),
                         {"haiku-writer": {"limerick-writer": POEM, "ode-writer": POEM}})
        self.assertEqual(handoffs.takers({}, ["haiku-writer"]), {})

    def test_the_check_gate_decides_each_taker_s_check_on_every_task_run(self):
        (self.repo / "evals" / "handoffs.json").write_text(json.dumps(
            {"limerick-writer": {"from": {"haiku-writer": POEM}}, "ode-writer": {"from": {"haiku-writer": NOTES}},
             "haiku-writer": {"none": "It takes a request."}}))
        self.planned()
        self.go((("run", self.ran([POND, HELLO])), ("check", gates.check_gate)))
        taken = [json.loads((self.store / "r1" / "runs" / key / "checks.json").read_text())["taken"]
                 for key in ("k1", "k2")]
        self.assertEqual([t["limerick-writer"]["outcome"] for t in taken], ["pass", "pass"])
        self.assertEqual([t["ode-writer"]["outcome"] for t in taken], ["fail", "fail"])  # neither run wrote notes
        self.assertEqual(taken[0]["limerick-writer"]["check"], "file_state")

    def test_a_round_whose_skills_no_pair_takes_from_decides_none_and_a_trigger_run_none(self):
        (self.repo / "evals" / "handoffs.json").write_text("{}\n")
        self.planned()
        self.go((("run", self.ran([POND])), ("check", gates.check_gate)))
        self.assertEqual(json.loads((self.store / "r1" / "runs" / "k1" / "checks.json").read_text())["taken"], {})
        (self.repo / "evals" / "handoffs.json").write_text(json.dumps({"limerick-writer": {"from": {
            "haiku-writer": POEM}}}))  # the kit as it is now, as a relabel reads it
        self.commit()

        def as_trigger(r):
            r.cases[("haiku-writer", "c1")].kind = "trigger"

        self.go((("run", self.ran([POND])), ("trigger", as_trigger), ("check", gates.check_gate)),
                at=sources.commit(self.repo))
        self.assertEqual(json.loads((self.store / "r1" / "runs" / "k1" / "checks.json").read_text())["taken"], {})

    def test_a_pair_whose_check_cannot_run_refuses_the_plan(self):
        broken = {"file": "poem.md", "check": {"name": "file_state", "args": {"path": "poem.md"}}}
        for pair, why in ((broken, "missing"), ({**POEM, "check": {"name": "no_such", "args": {}}}, "no check")):
            (self.repo / "evals" / "handoffs.json").write_text(json.dumps({"limerick-writer": {"from": {
                "haiku-writer": pair}}}))
            with self.subTest(why=why), self.assertRaisesRegex(rounds.RoundError, f"limerick-writer takes haiku-writer"
                                                                                   f"'s output .*{why}"):
                self.planned()
