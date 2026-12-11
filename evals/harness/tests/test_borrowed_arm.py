"""The borrowed arm (doc 11, Rounds, results and labels): the folders `evals/borrowed.json` maps a skill to,
installed in place of the skill where the host discovers them, proved, pinned by their own name, hashed again before
each run, hidden from every arm's view alike and protected from the case's text like the skill's own."""

import json
import shutil
import types
import unittest
from unittest import mock

from helpers import TempCase
from test_gates import Gated
from test_runs import COPIED, DRIFT, FAKE, JAIL, LOAD, POEM, SKILL_TEXT, VERSION, Round, Upstream
from test_world import AGENTS, INDEX, Adapter
from test_verdicts import with_rule

import arms
import backstop
import borrowed
import decision
import evidence
import gates
import goldens
import grades
import lint
import pregates
import regrade
import rounds
import runs
import skills
import sources
import verdicts
import world
from cases import Case, CaseError

PASSAGE = "Write down the season, the image and the turn of the poem before the first line is drafted."
PIN = "---\nname: pin-writer\ndescription: Plans a poem before it is written. Use when asked to plan.\n---\n\n" \
      f"# Pin writer\n\n{PASSAGE}\n"
FOLDER = "borrowed/2-planning/owner_repo/skills/pin-writer"
ROW = "| owner/repo | 1234567 | `skills/pin-writer` | MIT | `2-planning/owner_repo/skills/pin-writer` |\n"


class Worlds(TempCase):
    """The borrowed arm as the world builder plans, builds and proves it."""

    def setUp(self):
        super().setUp()
        self.skills = self.skill().parent
        folder = self.tmp / "borrowed" / "pin-writer"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(PIN)
        self.track(folder.parent)
        self.mapped = {"pin-writer": folder}

    def test_the_borrowed_arm_is_the_without_skill_arm_plus_each_folder_where_the_host_discovers_it(self):
        case = self.case({"README.md": "Notes app.\n", "AGENTS.md": AGENTS}, {"index": INDEX})
        base = world.build(case, Adapter, self.tmp / "base", self.skills)
        with_arm = world.build(case, Adapter, self.tmp / "with", self.skills, True)
        side = world.build(case, Adapter, self.tmp / "side", self.skills, borrowed=self.mapped)
        self.assertEqual(side.arm, arms.BORROWED)
        self.assertEqual([(i.name, i.targets) for i in side.installs], [("pin-writer", [".host/skills/pin-writer"])])
        rows = [line for line in (side.path / "AGENTS.md").read_text().split("\n") if "pin-writer" in line]
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0].startswith("| pin-writer | [.host/skills/pin-writer/SKILL.md]"))
        self.assertFalse((side.path / "skills" / "haiku-writer").exists())  # nothing of the skill under test
        proof = world.prove(case, Adapter, base, with_arm, self.skills, None, side, self.mapped)
        self.assertEqual(set(proof), {"without_skill", "with_skill", "borrowed_skill", "git_heads", "added"})
        (side.path / ".host" / "skills" / "pin-writer" / "SKILL.md").write_text(PIN + "More.\n")
        with self.assertRaises(CaseError):
            world.prove(case, Adapter, base, with_arm, self.skills, None, side, self.mapped)

    def test_a_borrowed_skill_never_installs_beside_the_skill_or_under_its_name(self):
        case = self.case({"README.md": "Notes app.\n"})
        for with_skill, mapped in ((True, self.mapped), (False, {"haiku-writer": self.mapped["pin-writer"]})):
            with self.subTest(with_skill=with_skill), self.assertRaisesRegex(CaseError, "in place of the skill"):
                world.plan(case, Adapter, with_skill, self.skills, None, mapped)

    def test_the_overlay_lists_every_install_of_the_case_so_each_arm_hides_the_same(self):
        case = self.case({"README.md": "Notes app.\n", "AGENTS.md": AGENTS}, {"index": INDEX})
        plain = evidence.overlay(case, Adapter, self.skills)
        layer = evidence.overlay(case, Adapter, self.skills, None, self.mapped)
        self.assertEqual({k: v for k, v in layer.items() if k != "installs"},
                         {k: v for k, v in plain.items() if k != "installs"})
        self.assertEqual([(one["skill"], one["paths"]) for one in evidence.installs_of(layer)],
                         [("haiku-writer", ["skills/haiku-writer", ".host/skills/haiku-writer"]),
                          ("pin-writer", [".host/skills/pin-writer"])])
        absent = self.case({"README.md": "Notes app.\n", "AGENTS.md": AGENTS}, {"index": INDEX}, skill="new-writer")
        layer = evidence.overlay(absent, Adapter, self.skills, None, self.mapped)  # a baseline round
        self.assertEqual(layer["index"], "AGENTS.md")
        self.assertIn("AGENTS.md", layer["edited"])
        self.assertEqual([one["skill"] for one in evidence.installs_of(layer)], ["new-writer", "pin-writer"])

    def test_the_borrowed_text_is_protected_like_the_skill_s_own(self):
        case = self.case({"README.md": "Notes app.\n"})
        base = world.build(case, Adapter, self.tmp / "base", self.skills)
        places = lint.visible(case, base)
        _, alone = lint.protected(case, places, set(), None)
        _, held = lint.protected(case, places, set(), None, others=[self.mapped["pin-writer"]])
        self.assertEqual(alone, set())
        self.assertTrue(held)
        _, both = lint.protected(case, places, set(), self.skills / "haiku-writer", others=[self.mapped["pin-writer"]])
        _, own = lint.protected(case, places, set(), self.skills / "haiku-writer")
        self.assertEqual(both, own | held)


    def test_a_borrowed_passage_the_skill_shares_is_not_the_skill_s_to_protect_in_the_borrowed_arm(self):
        shared = ("Count the syllables of every line twice before you answer, five then seven then five, and never "
                  "rhyme the last word")
        folder = self.mapped["pin-writer"]
        (folder / "SKILL.md").write_text(PIN + f"\n{shared}.\n")  # an adapted skill keeps borrowed words
        self.track(folder.parent)
        case = self.case({"README.md": "Notes app.\n"})
        base = world.build(case, Adapter, self.tmp / "base", self.skills)
        side = world.build(case, Adapter, self.tmp / "side", self.skills, borrowed=self.mapped)
        texts = [("final message", f"I read the skill: {shared}.")]
        skill = self.skills / "haiku-writer"
        longest = [max([n for _, n, _ in backstop.matches(backstop.protected(case, arm, skill, self.tmp), texts)],
                       default=0) for arm in (base, side)]
        self.assertGreaterEqual(longest[0], backstop.SPAN)  # a void in the arm that does not show it
        self.assertEqual(longest[1], 0)

def against(task, before, mapped, absent=False):
    """The measures of a skill whose round ran its previous version and a borrowed skill, and each arm's false-done
    tally (every run decided, none false done)."""
    cases = {"t": types.SimpleNamespace(kind="task", expectations=[])}
    scored = {("t", arm): [bool(o) for o in outcomes] for arm, outcomes in (
        ("with_skill", task), ("without_skill", (0, 0, 0)), (arms.PREVIOUS, before), (arms.BORROWED, mapped))}
    if absent:
        del scored[("t", "with_skill")], scored[("t", arms.PREVIOUS)]
    compared = (arms.BORROWED,) if absent else (arms.PREVIOUS, arms.BORROWED)
    tally = {("t", arm): {"false_done": 0, "decided": 3, "undecided": 0}
             for arm in ("with_skill", arms.PREVIOUS, arms.BORROWED)}
    return verdicts.summary(with_rule(cases), scored, compared, absent, {"listed": [], "cases": {}}, "team",
                            handoffs={"listed": [], "cases": {}}, rules=scored), tally


class Verdicts(unittest.TestCase):
    def test_a_skill_worse_than_the_borrowed_skill_is_unsupported_with_its_gap_named(self):
        found, tally = against((0, 0, 0), (0, 0, 0), (1, 1, 1))
        self.assertEqual((found["previous_pass_rate"], found["borrowed_pass_rate"]), (0.0, 1.0))
        self.assertEqual(decision.decide(found, [], false_done=tally)["gaps"][-2:],
                         ["task pass rate 0% below the borrowed skill's 100%",
                          "not better than the borrowed skill (ours ahead by: pass rate -100%, false-done rate 0%)"])
        found, tally = against((1, 1, 1), (1, 1, 1), (1, 1, 1))
        self.assertEqual({name: one["verdict"] for name, one in decision.judged(found, false_done=tally).items()
                          if name.startswith("borrowed")},
                         {"borrowed pass rate": "pass", "borrowed false-done rate": "pass",
                          "borrowed better": "fail"})  # equal is as good, never better (test_better)

    def test_a_baseline_round_reports_the_borrowed_skill_beside_the_runs_without_any(self):
        found, _ = against((), (), (1, 1, 0), absent=True)
        self.assertEqual((found["absent"], found["borrowed_pass_rate"], found["task_pass_rate"]), (True, 0.6667, None))
        self.assertEqual(sorted(found["runs"]), ["t, borrowed_skill", "t, without_skill"])
        tally = {("t", arms.BORROWED): {"false_done": 0, "decided": 3, "undecided": 0}}
        self.assertEqual(decision.doubts(found, [], tally), [])  # no with-skill arm: nothing to compare yet

    def test_a_row_whose_rule_is_not_on_the_allow_list_is_never_applied(self):
        odd = arms.Arm("odd_arm", None, True, True, "better", False, None, "odd")
        with mock.patch.object(arms, "BY_NAME", {**arms.BY_NAME, "odd_arm": odd}), \
                self.assertRaisesRegex(ValueError, "no comparison rule 'better'"):
            decision._compare("odd_arm", [], [], {})


def borrow(test, text):
    """Map `test`'s skill to one borrowed folder holding `text` as its `SKILL.md`, with its README row."""
    folder = test.repo / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(text)
    (test.repo / "borrowed" / "README.md").write_text("| Source | Commit | Path | Licence | Folder |\n" + ROW)
    test.git("init", "-q")
    test.git("add", "-A")
    test.entry = {"pin": "pin-writer", "source": "owner/repo", "commit": "1234567" + "0" * 33, "licence": "MIT",
                  "folders": {"pin-writer": {"path": FOLDER, "sha256": sources.tracked_digest(folder)}}}
    (test.repo / borrowed.FILE).write_text(json.dumps({"haiku-writer": test.entry}))


class Planned(Round):
    """A round whose skill `evals/borrowed.json` maps to one borrowed folder."""

    def setUp(self):
        super().setUp()
        borrow(self, PIN)

    def test_a_mapped_skill_s_task_case_runs_in_the_borrowed_arm_keyed_and_pinned_by_the_entry(self):
        record = self.plan()
        case = Case(self.case_dir, "haiku-writer")
        self.assertEqual(record["borrowed"], {"haiku-writer": self.entry})
        self.assertEqual(arms.of(record, case), (arms.WITHOUT, arms.WITH, arms.BORROWED))
        adapter = runs.rounds.adapter("fakehost", self.repo / "adapters")
        self.assertEqual(runs.pin(record, case, arms.BORROWED, adapter),
                         ("pin-writer", f"{world.discovery(case, adapter, 'pin-writer')}/SKILL.md"))
        self.assertIn("pin-writer", runs.lead(record, case, arms.BORROWED, adapter))
        self.assertEqual(runs.mapped(record, case, self.repo), {"pin-writer": self.repo / FOLDER})
        key = runs.key(record, "haiku-writer", "c1", arms.BORROWED, "fakehost", 1, DRIFT)
        changed = json.loads(json.dumps(record))
        changed["borrowed"]["haiku-writer"]["folders"]["pin-writer"]["sha256"] = "1" * 64
        self.assertNotEqual(key, runs.key(changed, "haiku-writer", "c1", arms.BORROWED, "fakehost", 1, DRIFT))
        with self.assertRaisesRegex(runs.RunError, "hashes to"):  # each run hashes the folders again
            runs.mapped(changed, case, self.repo)
        self.assertIsNone(runs.mapped({**record, "borrowed": {}}, case, self.repo))

    def test_a_round_builds_each_golden_with_the_borrowed_installs_for_grading_and_regrading_alike(self):
        record = self.plan()
        r = types.SimpleNamespace(record=record, repo=self.repo, skills=skills.folders(self.repo),
                                  modules={"fakehost": runs.rounds.adapter("fakehost", self.repo / "adapters")},
                                  hosts={"fakehost": {"drift": DRIFT}}, model=lambda host: "named-model")
        golden = goldens.Golden("g", {"changes": {"poem.md": "An old silent pond\n"}, "settled": {},
                                      "log": [{"kind": "message", "source": "observed", "text": "Done."}]})
        made, _ = grades.golden_bundle(r, golden, Case(self.case_dir, "haiku-writer"), "fakehost")
        self.assertEqual([one["skill"] for one in evidence.installs_of(made["overlay"])],
                         ["haiku-writer", "pin-writer"])
        self.assertIs(regrade.grades.golden_bundle, grades.golden_bundle)  # the regrader rebuilds it the same way

    def test_a_round_asks_golden_pairs_for_the_skill_and_each_borrowed_skill_its_arms_install(self):
        record, case = self.plan(), Case(self.case_dir, "haiku-writer")
        named = lambda record: grades.named(types.SimpleNamespace(record=record, repo=self.repo), case)
        self.assertEqual(named(record), ("haiku-writer", "pin-writer"))
        self.assertEqual(named({**record, "borrowed": {}}), ("haiku-writer",))  # nothing borrowed: the skill's pair

    def test_the_probe_skill_is_as_long_as_the_longest_borrowed_skill_too(self):
        long = PIN + "".join(f"Step {n}: name the image of this line first.\n" for n in range(300))
        borrow(self, long)
        record = self.plan()
        found = pregates.installed(types.SimpleNamespace(record=record, repo=self.repo,
                                                         skills=skills.folders(self.repo)))
        self.assertEqual(found, {"lines": long.count("\n"), "bytes": len(long.encode())})


class Gates(Gated):
    def test_the_lint_gate_stops_a_world_that_holds_a_passage_of_the_borrowed_skill(self):
        (self.case_dir / "world" / "README.md").write_text(f"# Notes app\n\n{PASSAGE}\n")
        self.planned()
        self.go(gates.GATES[1:2])  # not mapped: project text like any other
        borrow(self, PIN)
        self.store = self.tmp / "mapped"  # the same round, planned again with the mapping
        self.planned()
        with self.assertRaisesRegex(rounds.RoundError, "stopped at the lint gate: fakehost, haiku-writer/c1: .*"
                                                       "of the skill's own text"):
            self.go(gates.GATES[1:2])

    def test_the_lint_gate_stops_a_world_that_names_the_borrowed_skill_in_words(self):
        (self.case_dir / "world" / "README.md").write_text("# Notes app\n\nWe plan with the pin writer first.\n")
        borrow(self, PIN)
        self.planned()
        with self.assertRaisesRegex(rounds.RoundError, "README.md: names the skill \\('pin-writer'\\)"):
            self.go(gates.GATES[1:2])


@unittest.skipIf(JAIL, f"no containment on this machine: {JAIL}")
class Runs(Round):
    def setUp(self):
        super().setUp()
        borrow(self, PIN)
        self.upstream = Upstream()
        self.addCleanup(self.upstream.close)
        self.tool = self.tmp / "tool"
        shutil.copytree(FAKE, self.tool, ignore=shutil.ignore_patterns("adapter.py", "__pycache__"))
        self.adapter = runs.rounds.adapter("fakehost", self.repo / "adapters")

    def run_one(self, record, arm):
        return runs.run(record, self.store, Case(self.case_dir, "haiku-writer"), arm, "fakehost", 1, self.adapter,
                        DRIFT, VERSION, repo=self.repo, timeout=120,
                        operator_env={"PATH": f"{self.tool}:/usr/bin:/bin", "HTTPS_PROXY": self.upstream.url},
                        operator_home=self.tmp / "operator", host_paths=[self.tool])

    def test_a_borrowed_run_loads_its_pin_and_every_arm_records_the_same_installs(self):
        record = self.plan()
        made = {arm: self.run_one(record, arm) for arm in (arms.WITHOUT, arms.WITH, arms.BORROWED)}
        self.assertEqual({one["status"] for one in made.values()}, {"made"})  # the pin loaded: not `not loaded`
        self.assertEqual(len({one["key"] for one in made.values()}), 3)
        bundles = {arm: evidence.load(one["bundle"])[0] for arm, one in made.items()}
        self.assertEqual(bundles[arms.BORROWED]["arm"], arms.BORROWED)
        listed = [[one["skill"] for one in evidence.installs_of(b["overlay"])] for b in bundles.values()]
        self.assertEqual(listed, [["haiku-writer", "pin-writer"]] * 3)

    def test_a_borrowed_run_that_shows_our_skill_s_text_is_void_and_one_that_loads_nothing_is_not_loaded(self):
        (self.repo / "skills" / "haiku-writer" / "SKILL.md").write_text(SKILL_TEXT)
        self.prompt(json.dumps([LOAD, {"do": "write", "path": "poem.md", "text": COPIED},
                                {"do": "say", "text": "Done."}]))
        void = self.run_one(self.plan(), arms.BORROWED)  # the backstop reads the borrowed arm's runs
        self.assertEqual(void["status"], "void")
        self.assertIn("fingerprint hit", void["reason"])
        self.prompt(json.dumps(POEM))
        self.assertEqual(self.run_one({**self.plan(), "pinned": True}, arms.BORROWED)["status"], "not loaded")


if __name__ == "__main__":
    unittest.main()
