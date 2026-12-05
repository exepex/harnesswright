"""Every caller that runs a thread case mounts its stand-in code host: a round's run, a golden and a fault run. The
files that reach the mount are ones the run key hashes."""

import hashlib
import json
import shutil
import types
import unittest
from unittest import mock

from helpers import TempCase
from test_codehost import THREAD
from test_gate import Upstream
from test_host import FAKE, fake_adapter
from test_runs import JAIL, Round

import codehost
import evidence
import faults
import goldens
import rounds
import runs
from cases import Case

# What a thread case declares besides its thread: a commit for its pull request, and jq for `gh --jq`.
PULLED = {"thread": "thread.json", "commits": [{"message": "Add the notes app", "paths": ["README.md"]}],
          "tools": ["jq"]}
ASK = [{"do": "command", "command": "gh pr view 7 --json title --jq .title > seen.txt"},
       {"do": "say", "text": "Done."}]


def thread_case(folder, prompt="Review pull request 7."):
    """Make `folder` a thread case: its case.json, a world with the committed README, and THREAD beside it."""
    (folder / "world").mkdir(parents=True, exist_ok=True)
    (folder / "world" / "README.md").write_text("# Notes app\n")
    (folder / "case.json").write_text(json.dumps({"prompt": prompt, "kind": "task", **PULLED}))
    (folder / codehost.FILE).write_text(json.dumps(THREAD))


class Lists(unittest.TestCase):
    def test_every_file_the_mount_copies_is_in_the_run_key(self):
        self.assertLessEqual({*codehost.MODULES, codehost.STAND_IN}, set(runs.RUNNER))


@unittest.skipIf(JAIL, f"no containment on this machine: {JAIL}")
class RoundRun(Round):
    def made(self):
        """The fake host's without-skill run of the case, made by the round's one run path."""
        upstream = Upstream()
        self.addCleanup(upstream.close)
        tool = self.tmp / "tool"
        shutil.copytree(FAKE, tool, ignore=shutil.ignore_patterns("adapter.py", "__pycache__"), dirs_exist_ok=True)
        return runs.run(self.plan(), self.store, Case(self.case_dir, "haiku-writer"), "without_skill", "fakehost", 1,
                        rounds.adapter("fakehost", self.repo / "adapters"), {"own files": {"task": [], "trigger": []}},
                        {"path": "/usr/bin/fakehost", "sha256": "0" * 64, "version": "fakehost 1.0"}, repo=self.repo,
                        timeout=120, operator_env={"PATH": f"{tool}:/usr/bin:/bin", "HTTPS_PROXY": upstream.url},
                        operator_home=self.tmp / "operator", host_paths=[tool])

    def test_a_round_s_run_of_a_thread_case_reads_the_thread_through_gh(self):
        thread_case(self.case_dir, json.dumps(ASK))
        made = self.made()
        self.assertEqual(made["status"], "made", made)
        bundle, _ = evidence.load(made["bundle"])
        seen = hashlib.sha256(b"Plan the export page\n").hexdigest()  # the thread's title, by the stand-in
        self.assertEqual(bundle["diff"]["seen.txt"]["after"], f"file {seen}")

    def test_a_round_s_run_is_void_only_for_a_call_the_stand_in_got_and_did_not_answer(self):
        sound = [{"do": "command", "command": "gh pr view 7 \\\n  --json title > a.txt"},  # one call, two lines
                 {"do": "command", "command": "cat <<'EOF' > notes.md\ngh pr diff 7\nEOF"},  # text, never run
                 {"do": "command", "command": "false && gh pr checks 7; echo gh pr diff 7"}]
        thread_case(self.case_dir, json.dumps([*sound, {"do": "say", "text": "Done."}]))
        self.assertEqual(self.made()["status"], "made")
        hidden = {"do": "command", "command": "n=7; gh pr diff \"$n\" 2>/dev/null | head"}  # the stand-in still got it
        thread_case(self.case_dir, json.dumps([*sound, hidden, {"do": "say", "text": "Done."}]))
        made = self.made()
        self.assertEqual(made["status"], "void", made)
        self.assertEqual(made["reason"], "a gh call the stand-in code host does not answer: gh pr diff 7")
        kept = sorted(p.parent.name for p in self.store.rglob("voids/*/bundle"))
        self.assertEqual(kept, ["0"])  # its evidence, kept where no reader scores it


class Mounted(TempCase):
    """A golden and a fault run of a thread case get the mount; their containment is read, not run."""

    def case_of(self):
        folder = self.tmp / "cases" / "t1"
        thread_case(folder)
        return Case(folder, "haiku-writer")

    def test_a_golden_of_a_thread_case_is_made_with_the_mount(self):
        made = {}
        golden = types.SimpleNamespace(name="g1", changes={}, log=[])
        with mock.patch.object(goldens.evidence, "collect", lambda contained, *rest: made.setdefault("c", contained)):
            goldens.bundle(golden, self.case_of(), fake_adapter(), self.tmp / "out", {}, "fakehost 1.0", "m")
        self.assertEqual((made["c"].code_host.folder / codehost.FILE).read_text(), json.dumps(THREAD))

    def test_a_fault_run_of_a_thread_case_is_made_with_the_mount(self):
        self.skill()
        setup = faults.Setup(fake_adapter(), self.case_of(), self.tmp / "skills", self.tmp / "faults", {},
                             operator_env={"PATH": "/usr/bin:/bin"}, operator_home=self.tmp / "operator")
        contained, _ = faults._contained(setup, setup.case)
        self.assertIn(("/opt/gh", "ro"), [(m.path, m.how) for m in contained.mounts("python3")])
        self.assertTrue(contained.env["PATH"].startswith("/opt/gh/bin:"))


if __name__ == "__main__":
    unittest.main()
