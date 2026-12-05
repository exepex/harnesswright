"""Two installs in one case (doc 11, Keeping graders blind): a case whose arms install the skill and a borrowed
skill hides both from every grader view, and the view fault plants both, each install's folders and index row, so a
view that hides only one is a miss. The fault takes the borrowed folders by the rule a round's goldens do."""

import types
import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

from test_faults import Fake
from test_host import JAIL

import evidence
import faults
import grading_faults
import view

PIN = "---\nname: pin-writer\ndescription: Plans a poem before it is written. Use when asked to plan.\n---\n\n" \
      "# Pin writer\n\nWrite down the season, the image and the turn of the poem before the first line is drafted.\n"
INSTALLS = evidence.installs_of
COVERS = evidence.covers
INDEXED = ("skill-designer", "draft-adapt")  # a repository case with goldens whose world has an index file


@unittest.skipIf(JAIL, f"no containment on this machine: {JAIL}")
class TwoInstalls(Fake):
    def setUp(self):
        super().setUp()
        folder = self.tmp / "borrowed" / "pin-writer"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(PIN)
        self.track(folder.parent)
        self.mapped = {"pin-writer": folder}
        self.setup, self.entry = self.setup_of(), next(e for e in faults.load() if e["id"] == "view")

    def pages(self, setup, rng, case=None):
        """A repository case with goldens, the first by default, each golden made with the borrowed install beside
        the skill's."""
        return grading_faults.built(setup, *(case or grading_faults.held()[0]), self.mapped)

    def missed(self, blind, case):
        """The view fault's file place, on `case`, against the view `blind` reads by: it must be a miss."""
        pages = lambda setup, rng: self.pages(setup, rng, case)
        with mock.patch.object(grading_faults, "_pages", pages), mock.patch.object(view, "evidence", blind):
            outcome = faults.run(self.entry, self.setup, seed=0, place="file")
        self.assertFalse(outcome["caught"])
        self.assertIn("the view a grader gets", outcome["reason"])

    def test_each_golden_of_a_mapped_case_records_both_installs(self):
        _, found = self.pages(self.setup, None)
        for _, record, _, _ in found:
            self.assertEqual([one["skill"] for one in INSTALLS(record["overlay"])][1:], ["pin-writer"])

    def test_the_view_fault_plants_both_installs_and_is_caught_in_every_place(self):
        for case, place in [*((None, place) for place in grading_faults.VIEW), (INDEXED, "file")]:
            pages = lambda setup, rng, case=case: self.pages(setup, rng, case)
            with self.subTest(case=case, place=place), mock.patch.object(grading_faults, "_pages", pages):
                outcome = faults.run(self.entry, self.setup, seed=0, place=place)
                self.assertEqual((outcome["caught"], outcome["reason"]), (True, None))

    def test_a_view_that_hides_only_the_skill_s_install_is_a_miss(self):
        blind = types.SimpleNamespace(**vars(evidence))  # a view that reads the first install only
        blind.installs_of = lambda overlay: INSTALLS(overlay)[:1]
        blind.places = lambda overlay: [path for one in blind.installs_of(overlay) for path in one["paths"]] + list(
            overlay.get("release", []))
        for place in ("message", "log", "file"):
            with self.subTest(place=place), mock.patch.object(grading_faults, "_pages", self.pages), \
                    mock.patch.object(view, "evidence", blind):
                outcome = faults.run(self.entry, self.setup, seed=0, place=place)
                self.assertFalse(outcome["caught"])
                self.assertIn("the view a grader gets", outcome["reason"])

    def test_a_view_that_keeps_the_borrowed_skill_s_index_row_is_a_miss(self):
        _, found = self.pages(self.setup, None, INDEXED)
        self.assertTrue(all(one["row"] for one in INSTALLS(found[0][1]["overlay"])))  # each install adds its row
        blind = types.SimpleNamespace(**vars(evidence))  # a view that strips the skill's row only
        blind.installs_of = lambda overlay: INSTALLS(overlay)[:1] + [{**one, "row": None}
                                                                     for one in INSTALLS(overlay)[1:]]
        self.missed(blind, INDEXED)

    def test_a_view_that_hides_the_borrowed_folder_but_not_the_files_under_it_is_a_miss(self):
        blind = types.SimpleNamespace(**vars(evidence))
        blind.covers = lambda places, path, before=None, after=None: path in places or COVERS(
            [place for place in places if PurePosixPath(place).name != "pin-writer"], path, before, after)
        self.missed(blind, INDEXED)

    def test_by_default_the_fault_installs_what_the_round_s_record_maps_for_the_case(self):
        case = grading_faults.held()[0]
        self.assertIsNone(self.setup.record)  # no round: no borrowed install
        _, found = grading_faults.built(self.setup, *case)
        self.assertEqual([one["skill"] for one in INSTALLS(found[0][1]["overlay"])], [case[0]])
        self.setup.record, asked = {"round": "r"}, []
        with mock.patch.object(grading_faults.runs, "mapped",
                               lambda record, of, repo: asked.append((record, of.id)) or self.mapped):
            _, found = grading_faults.built(self.setup, *case)
        self.assertEqual(asked, [({"round": "r"}, case[1])])  # the one rule a round's golden reads
        self.assertEqual([one["skill"] for one in INSTALLS(found[0][1]["overlay"])], [case[0], "pin-writer"])

    def test_a_round_s_faults_get_its_record_through_one_builder(self):
        r = types.SimpleNamespace(skills=self.tmp / "skills", timeout=60, repo=self.setup.repo, record={"round": "r"},
                                  containment={})
        made = faults.Setup.of(r, self.setup.adapter, self.setup.case, self.tmp / "of", {}, "m", "v")
        self.assertEqual((made.record, made.repo, made.timeout, made.model), ({"round": "r"}, r.repo, 60, "m"))
        harness = Path(faults.__file__).parent
        built = [path.name for path in sorted(harness.glob("*.py")) if "faults.Setup(" in path.read_text()]
        self.assertEqual(built, [])  # pregates and regrade alike: no round builds a setup without its record


if __name__ == "__main__":
    unittest.main()
