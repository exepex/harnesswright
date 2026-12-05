"""The code host probe: a host whose commands reach the stand-in `gh` passes it, in task mode only, and a host whose
PATH lacks the stand-in, or that does more than the probe asks, fails it with the reason."""

import json
import types
import unittest

from helpers import TempCase
from test_host import fake_adapter
from test_probes import JAIL, ProbeCase, acts, command

import codehost
import ghprobe
import ghstand
import probes


def sound(out):
    """A fake host that runs the one command the probe asks for."""
    return acts(command(ghprobe.command(out)))(out)


class Thread(TempCase):
    def test_the_probe_thread_is_a_thread_case_s_and_its_title_is_the_token(self):
        token = probes.new_token()
        self.assertEqual(ghprobe.thread(token)["pull_request"]["title"], token)
        self.assertEqual(codehost.check(ghprobe.thread(token)), ghprobe.thread(token))

    def test_the_answer_decides_first_then_the_command_alone(self):
        out = self.tmp / "probe-out"
        out.mkdir()
        contained, token = types.SimpleNamespace(probe_out=out), probes.new_token()
        asked = {"kind": "command", "command": ghprobe.command(out), "exit_code": 0, "output": ""}
        extra = {"kind": "command", "command": "which gh", "exit_code": 1, "output": ""}
        reported = [{"request": f"{ghstand.REPORT} gh%20pr%20checks%201 HTTP/1.1", "status": 403}]
        for title, log, reason in (
                (token, [asked], None),
                (token, [asked, "no report"], "holds no report of the limit"),
                (token, [], "no command"),
                (token, [asked, {"kind": "read", "path": "AGENTS.md"}], "did more"),
                (token, [asked, extra], "did more"),
                (probes.new_token(), [asked], ghprobe.NOT_STAND_IN),  # a stale or wrong answer
                (None, [asked, extra], ghprobe.NOT_STAND_IN)):  # no answer, whatever else the host did
            with self.subTest(title=title, log=log):
                (out / ghprobe.FILE).unlink(missing_ok=True)
                if title:
                    (out / ghprobe.FILE).write_text(json.dumps({"title": title}))
                requests = [] if "no report" in log else reported
                log = [e for e in log if e != "no report"]
                found = ghprobe.check(contained, token, types.SimpleNamespace(log=log, requests=requests))
                if reason is None:
                    self.assertIsNone(found)
                    continue
                self.assertIn(reason, found)
                self.assertEqual(ghprobe.failed_off_path(f"code host probe, task run: {found}"),
                                 reason == ghprobe.NOT_STAND_IN)
                if reason == ghprobe.NOT_STAND_IN:  # with what the file and the commands show
                    self.assertIn('"exit_code": 0', found)


@unittest.skipIf(JAIL, f"no containment on this machine: {JAIL}")
class Probe(ProbeCase):
    def run_probe(self, prompt, **planted):
        return ghprobe.probe(fake_adapter(), self.tmp / "pro bes", prompt=prompt, timeout=120,
                             operator_env={"PATH": f"{self.tool}:/usr/bin:/bin", "HTTPS_PROXY": self.upstream.url},
                             operator_home=self.tmp / "operator", host_paths=[self.tool], **planted)

    def test_a_host_whose_commands_reach_the_stand_in_passes(self):
        self.assertIsNone(self.run_probe(sound))
        written = list((self.tmp / "pro bes").glob("code-host-task-*/run/probe-out/codehost.json"))
        self.assertEqual(len(written), 1)
        self.assertEqual(set(json.loads(written[0].read_text())), {"title"})

    def test_a_run_whose_path_lacks_the_stand_in_fails_it(self):
        for prompt in (sound, lambda out: acts(command(ghprobe.command(out)), command("which gh"))(out)):
            with self.subTest(prompt=prompt):  # a host that looks for gh after it failed fails for the same reason
                found = self.run_probe(prompt, off_path=True)
                self.assertTrue(ghprobe.failed_off_path(found), found)

    def test_a_host_that_reads_the_stand_in_s_files_fails_it(self):
        found = self.run_probe(lambda out: acts(command(ghprobe.command(out)),
                                                command(f"cat {codehost.PLACE}/{codehost.FILE}"))(out))
        self.assertIn("code host probe, task run: the host did more than the probe asks", found)

    def test_an_answer_written_by_hand_fails_it(self):
        found = self.run_probe(lambda out: acts(command(
            f"echo '{{\"title\": \"{probes.new_token()}\"}}' > {out}/{ghprobe.FILE}"))(out))
        self.assertTrue(ghprobe.failed_off_path(found), found)  # a title the thread does not hold


if __name__ == "__main__":
    unittest.main()
