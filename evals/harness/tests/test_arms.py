"""The arm table (arms.py): which arms a case runs in, which pin a load, and that every reader's answer comes from
the table's columns, not from an arm's name."""

import types
import unittest
from unittest import mock

import helpers  # noqa: F401 (puts the harness on the path)

import arms


def case(kind="task", skill="s", case_id="c"):
    return types.SimpleNamespace(skill=skill, id=case_id, kind=kind)


def record(**fields):
    return {"absent": [], "kinds": {"s": "team"}, "previous": {}, "situations": {}, "pinned": True, **fields}


class Table(unittest.TestCase):
    def test_the_names_are_the_table_s_and_each_arm_is_found_by_its_name(self):
        self.assertEqual(arms.NAMES, (arms.WITHOUT, arms.WITH, arms.PREVIOUS, arms.BORROWED))
        self.assertEqual([arms.BY_NAME[name].name for name in arms.NAMES], list(arms.NAMES))

    def test_a_team_skill_runs_without_and_with_and_its_previous_and_borrowed_on_task_cases_only(self):
        named = record(previous={"s": {}}, borrowed={"s": {}})
        self.assertEqual(arms.of(record(), case()), (arms.WITHOUT, arms.WITH))
        self.assertEqual(arms.of(named, case()), arms.NAMES)
        self.assertEqual(arms.of(named, case("trigger")), (arms.WITHOUT, arms.WITH))
        self.assertEqual(arms.allowed(named, "s", "c"), arms.NAMES)  # a key does not know the case's kind

    def test_an_internal_skill_has_no_baseline_and_a_skill_with_no_folder_has_only_the_baseline(self):
        self.assertEqual(arms.of(record(kinds={"s": "internal"}), case()), (arms.WITH,))
        self.assertEqual(arms.of(record(absent=["s"], previous={"s": {}}), case()), (arms.WITHOUT,))
        baseline = record(absent=["s"], previous={"s": {}}, borrowed={"s": {}})  # the borrowed skill is not it
        self.assertEqual(arms.of(baseline, case()), (arms.WITHOUT, arms.BORROWED))
        self.assertEqual(arms.compared(baseline, "s"), (arms.BORROWED,))
        self.assertEqual([arms.mine(name) for name in arms.NAMES], [False, True, True, False])

    def test_a_case_a_plain_agent_cannot_fail_runs_in_the_arm_under_test_only(self):
        alone = record(previous={"s": {}}, situations={"s": {"cases": {"c": "check-cannot-run"}}})
        self.assertEqual(arms.of(alone, case()), (arms.WITH,))

    def test_only_task_runs_of_an_arm_that_pins_its_load_are_pinned_and_only_in_a_pinned_round(self):
        self.assertEqual([arms.pinned(record(), case(), name) for name in arms.NAMES], [False, True, True, True])
        self.assertFalse(arms.pinned(record(), case("trigger"), arms.WITH))
        self.assertFalse(arms.pinned(record(pinned=None), case(), arms.WITH))

    def test_a_new_row_runs_where_its_columns_say_without_any_reader_naming_it(self):
        extra = arms.Arm("another_arm", None, True, True, arms.NOT_WORSE, False, None, "another")
        table = (*arms.TABLE, extra)
        with mock.patch.object(arms, "TABLE", table), \
                mock.patch.object(arms, "BY_NAME", {arm.name: arm for arm in table}):
            self.assertEqual(arms.of(record(), case()), (arms.WITHOUT, arms.WITH, "another_arm"))
            self.assertEqual(arms.of(record(), case("trigger")), (arms.WITHOUT, arms.WITH))
            self.assertTrue(arms.pinned(record(), case(), "another_arm"))
            self.assertIsNone(arms.ours("another_arm"))
            self.assertEqual(arms.compared(record(previous={"s": {}}), "s"), (arms.PREVIOUS, "another_arm"))

    def test_a_skill_s_label_compares_it_with_every_arm_that_is_neither_the_base_nor_under_test(self):
        self.assertEqual(arms.compared(record(previous={"s": {}}), "s"), (arms.PREVIOUS,))
        self.assertEqual(arms.compared(record(previous={"s": {}}, borrowed={"s": {}}), "s"),
                         (arms.PREVIOUS, arms.BORROWED))
        self.assertEqual(arms.compared(record(borrowed={"s": {}}), "s"), (arms.BORROWED,))
        self.assertEqual(arms.compared(record(), "s"), ())
        self.assertEqual(arms.compared(record(absent=["s"], previous={"s": {}}), "s"), ())


if __name__ == "__main__":
    unittest.main()
