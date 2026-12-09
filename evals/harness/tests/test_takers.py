"""The hand-off line (doc 11, Label): each pair the kit lists as taking a skill's output checks the skill's task
runs, and the label reports how many runs each accepts, outside every decided measure."""

import json

from test_grades import HELLO, POND, Pages

import gates
import handoffs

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
        record = self.planned()
        self.assertEqual(record["takers"], {"haiku-writer": {"limerick-writer": POEM, "ode-writer": NOTES}})
        self.go((("run", self.ran([POND, HELLO])), ("check", gates.check_gate)))
        taken = [json.loads((self.store / "r1" / "runs" / key / "checks.json").read_text())["taken"]
                 for key in ("k1", "k2")]
        self.assertEqual([t["limerick-writer"]["outcome"] for t in taken], ["pass", "pass"])
        self.assertEqual([t["ode-writer"]["outcome"] for t in taken], ["fail", "fail"])  # neither run wrote notes
        self.assertEqual(taken[0]["limerick-writer"]["check"], "file_state")

    def test_a_round_whose_skills_no_pair_takes_from_decides_none(self):
        self.planned()
        self.go((("run", self.ran([POND])), ("check", gates.check_gate)))
        self.assertEqual(json.loads((self.store / "r1" / "runs" / "k1" / "checks.json").read_text())["taken"], {})
