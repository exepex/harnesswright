"""Rule questions (doc 12, Rule questions): a case cites a question of its skill's one file by ID, the case reads
the question in its place with a `rule` source, that source counts like a contract's, and only a team skill's task
case may ask one."""

import json
import shutil
import unittest
from unittest import mock

from helpers import JUDGED, TempCase, expect
from cases import REPO

import cases
import cited
import kit
import rulequestions
import verdicts

QUESTION = {"rules": ["CORE-PLAN-03"], "text": "No target number is made up", "judged": JUDGED}
TEAM = "functional-planner"  # a skill of kind team in evals/kinds.json


class RuleQuestions(TempCase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(rulequestions, "SKILLS", self.tmp / "skills-evals")
        patch.start()
        self.addCleanup(patch.stop)

    def questions(self, questions=None, version=2):
        """The team skill's rule-questions.json, in its one place, `SKILLS/<skill>/`."""
        data = {"version": version, "questions": questions if questions is not None else {"S-1": QUESTION}}
        path = rulequestions.SKILLS / TEAM / rulequestions.FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
        return path

    def case(self, files, data=None, name=None, skill=TEAM):
        return super().case(files, data, name, skill)

    def test_a_cited_question_is_read_in_its_place_with_a_rule_source(self):
        self.questions()
        case = self.case({"README.md": "x"}, {"expectations": [expect("Writes a haiku."), {"rule": "S-1"}]})
        asked = case.expectations[1]
        self.assertEqual(asked, {"text": QUESTION["text"], "judged": JUDGED, "source": {"rule": {
            "question": "S-1", "rules": ["CORE-PLAN-03"], "version": 2}}})
        self.assertEqual(case.expectations[-1]["source"], "done")  # the done question still comes last

    def test_the_question_file_is_part_of_the_case_hash(self):
        path = self.questions()
        before = self.case({"README.md": "x"}, {"expectations": [{"rule": "S-1"}]}, name="a").sha256
        path.write_text(path.read_text().replace("made up", "invented"))
        self.assertNotEqual(self.case({"README.md": "x"}, {"expectations": [{"rule": "S-1"}]}, name="b").sha256,
                            before)

    def test_a_case_that_cites_none_needs_no_file(self):
        case = self.case({"README.md": "x"}, {"expectations": [expect("Writes a haiku.")]})
        self.assertEqual([e["source"] for e in case.expectations], ["format", "done"])

    def test_a_rule_expectation_counts_in_the_run_outcome_like_a_contract(self):
        self.questions()
        case = self.case({"README.md": "x"}, {"expectations": [expect("Writes a haiku."), {"rule": "S-1"}]})
        self.assertEqual(verdicts.task_outcome(case, [None] * 3, {"q1": "yes", "q2": "no", "q3": "yes"})[0], False)
        self.assertEqual(verdicts.task_outcome(case, [None] * 3, {"q1": "no", "q2": "yes", "q3": "yes"})[0], True)
        answers = {"q1": "no", "q2": "no", "q3": "yes"}  # the rule question failed
        self.assertEqual([verdicts.task_outcome(case, [None] * 3, answers, source)[0] for source in verdicts.SOURCES],
                         [None, False])  # no contract expectation here, so no contract rate

    def test_the_lint_reads_no_world_quote_for_it_and_counts_it_as_scored(self):
        self.questions()
        case = self.case({"README.md": "x"}, {"expectations": [{"rule": "S-1"}]})
        quotes, problems = cited.citations(case, [])
        self.assertEqual((quotes, problems), ([None, None], []))
        unscored = self.case({"README.md": "x"}, {"expectations": [expect("Writes a haiku.")]})
        self.assertIn("needs at least one contract or rule expectation", " ".join(cited.citations(unscored, [])[1]))

    def test_a_copy_of_the_case_reads_the_same_questions(self):
        self.questions()
        case = self.case({"README.md": "x"}, {"expectations": [{"rule": "S-1"}]}, name="c1")
        copy = self.tmp / "gate" / "cases" / "c1"
        shutil.copytree(case.folder, copy, symlinks=True)  # as faults._copy plants in a copy
        self.assertEqual(cases.Case(copy, TEAM).expectations, case.expectations)

    def test_only_a_team_skills_task_case_asks_one(self):
        self.questions()
        for skill in ("skill-designer", "haiku-writer"):  # internal, and no kind
            with self.subTest(skill=skill), self.assertRaisesRegex(cases.CaseError, "only a team skill's task case"):
                self.case({"README.md": "x"}, {"expectations": [{"rule": "S-1"}]}, skill=skill)
        with self.assertRaisesRegex(cases.CaseError, "only a team skill's task case"):
            self.case({"README.md": "x"}, {"kind": "trigger", "should_trigger": True, "split": "train",
                                           "index": {"file": "AGENTS.md", "after": "| Skill |", "row": "| {name} |"},
                                           "expectations": [{"rule": "S-1"}]})

    def test_a_case_cites_a_question_the_file_holds_once(self):
        self.questions()
        for refs, reason in (([{"rule": "S-9"}], "has no question S-9"),
                             ([{"rule": "S-1"}, {"rule": "S-1"}], "cites each rule question once")):
            with self.subTest(refs=refs), self.assertRaisesRegex(cases.CaseError, reason):
                self.case({"README.md": "x"}, {"expectations": refs})
        with self.assertRaisesRegex(cases.CaseError, "expectations must be"):
            self.case({"README.md": "x"}, {"expectations": [{"rule": "s1"}]})
        with self.assertRaisesRegex(cases.CaseError, "expectations must be"):
            self.case({"README.md": "x"}, {"expectations": [{"rule": "S-1", "text": "restated"}]})

    def test_a_case_that_cites_one_needs_the_file(self):
        with self.assertRaisesRegex(cases.CaseError, "rule-questions.json"):
            self.case({"README.md": "x"}, {"expectations": [{"rule": "S-1"}]})

    def test_the_file_has_one_shape_and_cites_active_rules_only(self):
        wrong = (({}, "questions: {ID: question}"),
                 ({"S1": QUESTION}, "'S1' is not a question ID"),
                 ({"S-1": {**QUESTION, "extra": 1}}, "S-1: must be"),
                 ({"S-1": {**QUESTION, "rules": []}}, "S-1: must be"),
                 ({"S-1": {**QUESTION, "judged": {"question": "Q?"}}}, "S-1: must be"),
                 ({"S-1": {**QUESTION, "rules": ["CORE-SKILL-02"]}}, "CORE-SKILL-02 is not an active rule"),
                 ({"S-1": {**QUESTION, "rules": ["CORE-NONE-99"]}}, "CORE-NONE-99 is not an active rule"))
        for questions, reason in wrong:
            with self.subTest(questions=questions), self.assertRaisesRegex(cases.CaseError, reason):
                rulequestions.load(self.questions(questions))
        for version in (0, "2", True):
            with self.subTest(version=version), self.assertRaisesRegex(cases.CaseError, "a whole number from 1"):
                rulequestions.load(self.questions(version=version))
        self.assertEqual(rulequestions.load(self.questions()), ({"S-1": QUESTION}, 2))
        twice = self.questions()
        twice.write_text('{"version": 2, "questions": {"S-1": %s, "S-1": %s}}' % ((json.dumps(QUESTION),) * 2))
        with self.assertRaisesRegex(cases.CaseError, "a key is given twice"):
            rulequestions.load(twice)



class Shipped(unittest.TestCase):
    def test_each_rule_question_file_in_the_repository_loads_and_is_a_kit_part(self):
        found = sorted(rulequestions.SKILLS.glob(f"*/{rulequestions.FILE}"))
        self.assertTrue(found)
        listed = kit.parts()["rule questions"]
        for path in found:
            with self.subTest(path.parent.name):
                questions, version = rulequestions.load(path)
                self.assertGreaterEqual(version, 1)
                self.assertTrue(questions)
                self.assertIn(path.relative_to(REPO).as_posix(), listed)

if __name__ == "__main__":
    unittest.main()
