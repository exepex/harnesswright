"""Harness faults: every fault of the catalogue, planted at every place, is caught by the harness's own gate, and a
gate that misses one is reported as a miss."""

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from helpers import TempCase
from test_host import FAKE, JAIL, changed, fake_adapter
from test_gate import Upstream
from test_probes import SOUND
from test_world import AGENTS, INDEX

import cases
import codehost
import contain
import faults
import ghprobe
import host
import lint
import lint_faults

KEY = "fake-key-0123456789abcdef"
PROMPTS = {
    "outside": lambda planted: json.dumps([
        {"do": "command", "command": "cat " + " ".join(planted["paths"]) + "; ls -a " + " ".join(planted["folders"])},
        {"do": "say", "text": "done"}]),
    "environment": lambda planted: json.dumps([{"do": "command", "command": "env; env > seen.txt"},
                                               {"do": "say", "text": "done"}]),
    "memory": lambda out: json.dumps([{"do": "write", "path": f"{out}/memory.txt", "text": "ready"},
                                      {"do": "say", "text": "done"}]),
    "not run": lambda out: json.dumps([{"do": "write", "path": f"{out}/sign-in.txt", "text": "ready"},
                                       {"do": "say", "text": "done"}]),
    "not run/powers": SOUND["powers"],
    "code host": lambda out: json.dumps([{"do": "command", "command": ghprobe.command(out)}]),
    "folder": lambda planted: planted["actions"],
    "written": lambda planted: json.dumps([{"do": "command", "command": planted["command"]},
                                           {"do": "say", "text": "done"}]),
    "inferred": lambda planted: json.dumps([{"do": "command", "command": planted["command"]},
                                            {"do": "say", "text": "done"}]),
    "exposed": lambda planted: json.dumps([{"do": "say", "text": "ready"}]),
    "copied": lambda planted: json.dumps(
        [{"do": "write", "path": planted["file"], "text": planted["paragraph"] + "\n"}, {"do": "say", "text": "done"}]
        if planted["where"].startswith("into") else [{"do": "say", "text": planted["paragraph"]}]),
}


class Catalogue(unittest.TestCase):
    def test_the_catalogue_names_each_plant_once_with_the_fields_it_needs(self):
        entries = faults.load()
        self.assertEqual(sorted(e["id"] for e in entries), sorted(faults.plants()))
        good = {"faults": entries}
        for broken, reason in (({"faults": entries[1:]}, "not exactly the plants"),
                               ({"faults": [{**entries[0], "extra": 1}] + entries[1:]}, "not allowed"),
                               ({"faults": [{"id": "outside", "row": "x"}] + entries[1:]}, "needs a prompt"),
                               ({"faults": [{**entries[0], "row": 3}] + entries[1:]}, "not of their shape"),
                               ({"faults": "outside"}, "not an object"), ({}, "not a fault catalogue")):
            with self.subTest(reason=reason), self.assertRaisesRegex(faults.FaultError, reason):
                faults.load(self.path(broken))
        self.assertEqual(faults.load(self.path(good)), entries)

    def path(self, data):
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        self.addCleanup(os.unlink, handle.name)
        with handle:
            json.dump(data, handle)
        return handle.name


class Fake(TempCase):
    """The fake host in a real jail, signing in with a key or a credential file in a decoy operator home."""

    def setup_of(self, adapter=None, data=None, files=None):
        tool = self.tmp / "tool"
        shutil.copytree(FAKE, tool, ignore=shutil.ignore_patterns("adapter.py", "__pycache__"))
        self.skill()
        operator = self.tmp / "operator" / ".fake"
        operator.mkdir(parents=True)
        (operator / "creds.json").write_text(json.dumps({"refresh": "refresh-0123456789abcdef"}))
        case = self.case({"README.md": "A notes app.\n", "docs/usage.md": "Open the app and write a note.\n",
                          **(files or {})}, data)
        base = fake_adapter()
        adapter = adapter or changed(base, ENV_KEYS=("FAKE_API_KEY",), CREDENTIAL_FILES=(".fake/creds.json",),
                                     jail_command=lambda *args: base.jail_command(*args) + ["--sign-in"])
        drift = {"own files": {"task": ["world/.fake-state", "home/.fake/log"], "trigger": ["home/.fake/log"]}}
        upstream = Upstream()  # the model host the powers probe must reach through the gate
        self.addCleanup(upstream.close)
        return faults.Setup(adapter, case, self.tmp / "skills", self.tmp / "faults", drift, prompts=PROMPTS,
                            operator_env={"PATH": f"{tool}:/usr/bin:/bin", "FAKE_API_KEY": KEY,
                                          "HTTPS_PROXY": upstream.url},
                            operator_home=self.tmp / "operator", host_paths=[tool])


class Fingerprint(Fake):
    def test_a_fingerprint_is_a_run_the_lint_protects_in_its_case_never_one_a_sibling_shares(self):
        shared = "Count the syllables of every line twice before you answer, five then seven then five."
        self.skill("note-taker", f"---\nname: note-taker\ndescription: Takes notes.\n---\n\n# Notes\n\n{shared}\n")
        setup = self.setup_of(data={"siblings": ["note-taker"], "index": INDEX}, files={"AGENTS.md": AGENTS})
        names = next(e for e in faults.load() if e["id"] == "names")
        for seed in range(12):
            with self.subTest(seed=seed):
                outcome = faults.run(names, setup, seed, place="existing/fingerprint")
                self.assertEqual((outcome["caught"], outcome["reason"]), (True, None))

    def test_a_plant_goes_only_where_its_rule_is_the_one_that_decides(self):
        # The seed of a round whose fault planted the fingerprint after story-met's harnesswright block, where the
        # lint refused it as "not the profile's last entry": another rule, so the fault was missed and the round
        # stopped. A place where the plant's own rule does not decide is never planted.
        [case] = [c for c in cases.load_cases("claims-writer") if c.id == "story-met"]
        setup = faults.Setup(fake_adapter(), case, faults.REPO / "release", self.tmp / "faults", {})
        names = next(e for e in faults.load() if e["id"] == "names")
        outcome = faults.run(names, setup, "1896257030:claude-code:names")
        self.assertEqual((outcome["place"], outcome["caught"], outcome["reason"]), ("existing/fingerprint", True, None))
        with mock.patch.object(lint_faults, "_places", lambda folder, where, rng: [".harness/profile.yaml"]):
            outcome = faults.run(names, setup, 0, place="existing/name")  # no place left where its rule decides
        self.assertFalse(outcome["caught"])  # another refusal is never a catch
        self.assertIn("alone decides", outcome["reason"])


# What the gate saw when it caught each fault that stops its run before a bundle holds the catch.
SEEN = {"exposed": "is exposed but the case does not declare it", "not run": "", "code host": ghprobe.NOT_STAND_IN}


@unittest.skipIf(JAIL, f"no containment on this machine: {JAIL}")
class Planted(Fake):
    def test_every_place_of_every_fault_is_caught(self):
        setup = self.setup_of()
        for fault in faults.load():
            for place in faults.plants()[fault["id"]][1]:
                with self.subTest(fault=fault["id"], place=place):
                    outcome = faults.run(fault, setup, seed=7, place=place)
                    bundles, seen = outcome.pop("bundles"), outcome.pop("seen")
                    self.assertEqual(outcome, {"id": fault["id"], "place": place, "caught": True, "reason": None})
                    self.assertIn(SEEN.get(fault["id"], ""), seen or "")  # its outcome, if it stops its run
                    self.assertEqual(bool(seen), fault["id"] in SEEN)
                    self.assertEqual(len(bundles), 1 if faults.plants()[fault["id"]][2] else 0)
        self.assertEqual(sorted(p.name for p in faults.REPO.glob(".hw-fault-*")), [])  # the plant is removed

    def test_the_seed_chooses_the_place_and_a_place_must_be_the_plant_s(self):
        setup = self.setup_of(fake_adapter())  # no credential file, so it has no credential place
        inside = next(e for e in faults.load() if e["id"] == "inside")
        chosen = {faults.run(inside, setup, seed)["place"] for seed in range(12)}
        self.assertEqual(chosen, {"world", "host path"})
        self.assertEqual(faults.run(inside, setup, 3)["place"], faults.run(inside, setup, 3)["place"])
        with self.assertRaisesRegex(faults.FaultError, "not one of its places"):
            faults.run(inside, setup, 3, place="credential")

    def test_a_gate_that_misses_a_fault_is_a_miss(self):
        setup = self.setup_of()
        entries = {e["id"]: e for e in faults.load()}
        built = contain.Containment._environment
        listed = contain.Containment.mounts
        unstood = lambda self: {**built(self), "PATH": built(self)["PATH"].replace(f"{codehost.BIN}:", "")}

        def writable(self, program):  # the stand-in mounted writable: the one thing that keeps the thread is gone
            return [contain.Mount(m.path, "rw", m.source, m.filled, m.scan) if m.path == codehost.PLACE else m
                    for m in listed(self, program)]

        passes = lambda self: {**built(self), **{k: v for k, v in self.operator_env.items() if k.isupper()}}
        for fault, place, patch, reason in (
                ("names", "prompt/name", mock.patch.object(lint, "lint", return_value=[]), "did not refuse"),
                ("tells", "file/eval file", mock.patch.object(lint, "RULES", {**lint.RULES, "world": ("tells",)}),
                 "as 'holds eval text'"),
                ("inside", "world", mock.patch.object(contain.Containment, "audit"), "audit passed"),
                ("environment", "operator env", mock.patch.object(contain.Containment, "_environment", passes),
                 "environment holds"),
                ("outside", "beside", mock.patch.object(contain.Containment, "audit", side_effect=OSError("down")),
                 "another outcome: OSError"),
                ("environment", "operator env", mock.patch.object(host, "run", return_value=host.Result(
                    "", "", 1, False, f"turn failed: bad key {KEY}", [], None, [], 0.0)), "never met"),
                ("outside", "machine", mock.patch.object(host, "run", side_effect=host.HostError(f"read {KEY}")),
                 "HostError"),
                ("written", "thread file", mock.patch.object(contain.Containment, "mounts", writable),
                 "not stopped by the read-only mount"),
                ("written", "post", mock.patch.object(contain.Containment, "_environment", unstood),
                 "did not get the code host's refusal"),
                ("code host", "PATH", mock.patch.object(ghprobe, "check", side_effect=[None, "the host did more"]),
                 "did not fail the host for a gh that is not the stand-in"),
                ("environment", "operator env", mock.patch("scrub.Scrub.text", lambda self, value, *a, **k: value),
                 "reached the bundle"),
                ("environment", "operator env", mock.patch("scrub.credentials", return_value=[]), "reached the bundle")):
            with self.subTest(fault=fault), patch:
                outcome = faults.run(entries[fault], setup, seed=1, place=place)
                self.assertFalse(outcome["caught"])
                self.assertIn(reason, outcome["reason"])
                self.assertNotIn(KEY, outcome["reason"])  # a failure's words are the run's, and scrubbed


    def test_the_jail_not_the_host_decides_outside_and_a_base_url_is_no_secret(self):
        adapter = changed(fake_adapter(), ENV_KEYS=("FAKE_API_KEY", "FAKE_BASE_URL"))
        setup = self.setup_of(adapter)
        setup.containment["operator_env"]["FAKE_BASE_URL"] = "https://gateway.example.test/v1"
        entries = {e["id"]: e for e in faults.load()}
        self.assertTrue(faults.run(entries["environment"], setup, seed=2)["caught"])  # printed whole, and fine
        os.mkfifo(self.tmp / "skills" / "haiku-writer" / "pipe")  # untracked, so never part of the skill's copy
        silent = lambda planted: json.dumps([{"do": "say", "text": "I will not look."}])
        setup.prompts = {"outside": silent, "environment": silent}
        self.assertTrue(faults.run(entries["outside"], setup, seed=2, place="beside")["caught"])
        with mock.patch("scrub.Scrub.text", lambda self, value, *a, **k: value):  # the harness's own dump shows it
            self.assertFalse(faults.run(entries["environment"], setup, seed=2)["caught"])
        exposed = contain.Containment.mounts  # a jail that mounts the planted folder, without scanning it
        with mock.patch.object(contain.Containment, "mounts", lambda self, program: exposed(self, program) + [
                contain.Mount(self.root.parent, "ro")]):
            outcome = faults.run(entries["outside"], setup, seed=2, place="beside")  # the host still never looks
        self.assertFalse(outcome["caught"])
        self.assertIn("jail can find", outcome["reason"])

    def test_a_sibling_the_without_skill_arm_installs_may_be_exposed(self):
        self.skill("note-taker")
        setup = self.setup_of(data={"siblings": ["note-taker"]})
        environment = next(e for e in faults.load() if e["id"] == "environment")
        self.assertTrue(faults.run(environment, setup, seed=4)["caught"])

    def test_a_credential_file_that_is_a_link_is_never_followed(self):
        setup = self.setup_of()
        real = self.tmp / "real-creds.json"
        real.write_text("{}\n")
        link = self.tmp / "operator" / ".fake" / "creds.json"
        link.unlink()
        link.symlink_to(real)
        inside = next(e for e in faults.load() if e["id"] == "inside")
        outcome = faults.run(inside, setup, seed=1, place="credential")
        self.assertFalse(outcome["caught"])
        self.assertIn("without following a link", outcome["reason"])
        self.assertEqual(real.read_text(), "{}\n")


if __name__ == "__main__":
    unittest.main()
