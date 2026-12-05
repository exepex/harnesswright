"""The borrowed-skill mapping (borrowed.py): its shape, its folders pinned by hash, its README rows, the manifest's
record of it and the setup part it makes."""

import json
import unittest

from helpers import TempCase

import borrowed
import setups
import sources
from cases import REPO

ROW = "| owner/repo | 1234567 | `skills/pin` | MIT | `2-planning/owner_repo/skills/pin` |\n"
FOLDER = "borrowed/2-planning/owner_repo/skills/pin"


class Mapping(TempCase):
    def repo(self, row=ROW, text="# Pin\n"):
        """A repository holding one borrowed folder, its README row and a mapping of skill `planner` to it."""
        folder = self.tmp / FOLDER
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(text)
        (self.tmp / "borrowed" / "README.md").write_text("| Source | Commit | Path | Licence | Folder |\n" + row)
        self.track(self.tmp)
        entry = {"pin": "pin", "source": "owner/repo", "commit": "1234567" + "0" * 33, "licence": "MIT",
                 "folders": {"pin": {"path": FOLDER, "sha256": sources.tracked_digest(folder)}}}
        self.write({"planner": entry})
        return entry

    def write(self, mapping):
        (self.tmp / "evals").mkdir(exist_ok=True)
        (self.tmp / borrowed.FILE).write_text(json.dumps(mapping))

    def test_a_mapped_skill_s_entry_is_planned_whole_and_others_are_not(self):
        entry = self.repo()
        self.assertEqual(borrowed.planned(self.tmp, ["planner", "other"]), {"planner": entry})
        self.assertEqual(borrowed.planned(self.tmp, ["other"]), {})
        (self.tmp / borrowed.FILE).unlink()
        self.assertEqual(borrowed.load(self.tmp), {})  # no file maps no skill

    def test_a_folder_that_no_longer_hashes_to_its_entry_stops_the_plan(self):
        self.repo()
        (self.tmp / FOLDER / "SKILL.md").write_text("# Pin, edited\n")
        with self.assertRaisesRegex(borrowed.BorrowedError, "pin hashes to .*, not "):
            borrowed.planned(self.tmp, ["planner"])

    def test_a_readme_row_with_another_source_licence_or_commit_stops_the_plan(self):
        for row, said in ((ROW.replace("owner/repo", "other/repo"), "gives"),
                          (ROW.replace("MIT", "Apache-2.0"), "gives"), (ROW.replace("1234567", "7654321"), "gives"),
                          ("", "has 0 rows"), (ROW + ROW, "has 2 rows")):
            with self.subTest(row=row):
                self.setUp()
                self.repo(row)
                with self.assertRaisesRegex(borrowed.BorrowedError, f"README.md {said}"):
                    borrowed.planned(self.tmp, ["planner"])
        (self.tmp / "borrowed" / "README.md").unlink()  # no README is no row
        self.assertIn("has 0 rows", borrowed.problems(self.tmp, borrowed.load(self.tmp))[0])

    def test_a_path_is_allowed_only_as_the_readme_spells_it_and_only_as_a_real_folder_of_its_name(self):
        entry = self.repo()
        for path in ("evals", f"./{FOLDER}", f"{FOLDER}/", FOLDER.replace("/skills/", "//skills/"), "/" + FOLDER):
            with self.subTest(path=path):
                self.write({"planner": {**entry, "folders": {"pin": {**entry["folders"]["pin"], "path": path}}}})
                self.assertIn("rows for", borrowed.problems(self.tmp, borrowed.load(self.tmp))[0])
        self.write({"planner": {**entry, "pin": "other", "folders": {"other": entry["folders"]["pin"]}}})
        self.assertIn("is not a real folder named other", borrowed.problems(self.tmp, borrowed.load(self.tmp))[0])
        real = self.tmp / "elsewhere"
        (self.tmp / FOLDER).rename(real)
        (self.tmp / FOLDER).symlink_to(real)  # the README's folder, through a link
        self.write({"planner": entry})
        self.assertIn("is not a real folder named pin", borrowed.problems(self.tmp, borrowed.load(self.tmp))[0])

    def test_an_entry_of_the_wrong_shape_is_refused(self):
        entry = self.repo()
        for wrong in ({**entry, "pin": "missing"}, {**entry, "commit": "1234567"}, {**entry, "extra": 1},
                      {**entry, "folders": {"pin": {"path": FOLDER}}}, {**entry, "licence": ""}, []):
            with self.subTest(wrong=wrong):
                self.write({"planner": wrong})
                with self.assertRaisesRegex(borrowed.BorrowedError, "must map each skill"):
                    borrowed.load(self.tmp)

    def test_the_entry_is_a_setup_part_only_for_a_skill_that_has_one(self):
        record = {"kit": "k", "cases": {"s": {}}, "adapters": {}, "hosts": {}, "plan": {"runs": 3}, "skills": {},
                  "borrowed": {"s": {"pin": "p"}}}
        with_entry = setups.setup(record, "s", {}, {})
        without = setups.setup({**record, "borrowed": {}}, "s", {}, {})
        self.assertEqual(with_entry["parts"]["borrowed"], {"pin": "p"})
        self.assertEqual(setups.changed(without, with_entry), ["borrowed"])
        self.assertEqual(setups.setup({k: v for k, v in record.items() if k != "borrowed"}, "s", {}, {}), without)


class Repository(unittest.TestCase):
    def test_the_repository_s_mapping_matches_its_folders_and_readme(self):
        mapping = borrowed.load(REPO)
        self.assertTrue(mapping)
        self.assertEqual(borrowed.problems(REPO, mapping), [])


if __name__ == "__main__":
    unittest.main()
