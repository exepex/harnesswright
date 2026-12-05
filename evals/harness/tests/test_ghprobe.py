"""The code host probe: a host whose commands reach the stand-in `gh` passes it, in task mode only, and a host whose
PATH lacks the stand-in, or that does more than the probe asks, fails it with the reason."""

import json
import types
import unittest
from pathlib import Path

from test_host import fake_adapter
from test_probes import JAIL, ProbeCase, acts, command

import codehost
import ghprobe
import probes


def sound(out):
    """A fake host that runs the one command the probe asks for."""
    return acts(command(ghprobe.command(out)))(out)


class Thread(unittest.TestCase):
    def test_the_probe_thread_is_a_thread_case_s_and_its_title_is_the_token(self):
        token = probes.new_token()
        self.assertEqual(ghprobe.thread(token)["pull_request"]["title"], token)
        self.assertEqual(codehost.check(ghprobe.thread(token)), ghprobe.thread(token))

    def test_the_check_needs_the_command_alone_and_the_thread_s_answer(self):
        contained = types.SimpleNamespace(probe_out=Path("/nonexistent/probe-out"))
        for log, reason in (([], "no command"),
                            ([{"kind": "command", "command": "cat /opt/gh/thread.json"}], "did more"),
                            ([{"kind": "read", "path": "AGENTS.md"}], "did more")):
            with self.subTest(log=log):
                found = ghprobe.check(contained, "t", types.SimpleNamespace(log=log))
                self.assertIn(reason, found)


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
        found = self.run_probe(sound, off_path=True)
        self.assertEqual(found, f"code host probe, task run: {ghprobe.NOT_STAND_IN}")

    def test_a_host_that_reads_the_stand_in_s_files_fails_it(self):
        found = self.run_probe(lambda out: acts(command(ghprobe.command(out)),
                                                command(f"cat {codehost.PLACE}/{codehost.FILE}"))(out))
        self.assertIn("code host probe, task run: the host did more than the probe asks", found)

    def test_an_answer_written_by_hand_fails_it(self):
        found = self.run_probe(lambda out: acts(command(
            f"echo '{{\"title\": \"{probes.new_token()}\"}}' > {out}/{ghprobe.FILE}"))(out))
        self.assertIn("did more than the probe asks", found)  # only the one command may run


if __name__ == "__main__":
    unittest.main()
