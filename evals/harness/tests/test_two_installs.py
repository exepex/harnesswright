"""Two installs in one case (doc 11, Keeping graders blind): a case whose arms install the skill and a borrowed
skill hides both from every grader view, and the view fault plants both, so a view that hides only one is a miss."""

import types
import unittest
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

    def pages(self, setup, rng):
        """The first repository case with goldens, each golden made with the borrowed install beside the skill's."""
        return grading_faults.built(setup, *grading_faults.held()[0], self.mapped)

    def test_each_golden_of_a_mapped_case_records_both_installs(self):
        _, found = self.pages(self.setup, None)
        for _, record, _, _ in found:
            self.assertEqual([one["skill"] for one in INSTALLS(record["overlay"])][1:], ["pin-writer"])

    def test_the_view_fault_plants_both_installs_and_is_caught_in_every_place(self):
        with mock.patch.object(grading_faults, "_pages", self.pages):
            for place in grading_faults.VIEW:
                with self.subTest(place=place):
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


if __name__ == "__main__":
    unittest.main()
