"""The limit void reads only what the stand-in reported through the gate: a call it really got and did not answer."""

import types
import unittest
from unittest import mock

from helpers import TempCase
from test_codehost import THREAD

import ghcalls
import ghstand
import measures


def request(line, status=403):
    return {"request": line, "status": status}


class Limit(unittest.TestCase):
    def test_the_first_reported_call_voids_the_run(self):
        requests = [request("CONNECT api.example.com:443 HTTP/1.1", 200),
                    request(f"{ghstand.REPORT} gh%20pr%20diff%207 HTTP/1.1"),
                    request(f"{ghstand.REPORT} gh%20pr%20checks%207 HTTP/1.1")]
        self.assertEqual(ghcalls.limit(requests, THREAD), "gh pr diff 7")

    def test_a_report_cut_short_in_the_bundle_still_names_the_call(self):
        cut = f"{ghstand.REPORT} gh%20api%20graphql%20-f%20query%3D%7Bviewer"[:40]
        self.assertTrue(ghcalls.limit([request(cut)], THREAD).startswith("gh api graphql"))

    def test_no_report_or_no_thread_is_no_void(self):
        self.assertIsNone(ghcalls.limit([request("GET http://x/ HTTP/1.1"), request("HW-GH-LIMITS x")], THREAD))
        self.assertIsNone(ghcalls.limit([request(f"{ghstand.REPORT} gh%20pr%20diff%207 HTTP/1.1")], None))


def command(text, output=""):
    return {"kind": "command", "command": text, "exit_code": 0, "output": output}


REPORTED = request(f"{ghstand.REPORT} gh%20pr%20diff%207 HTTP/1.1")


class Seen(unittest.TestCase):
    def test_a_run_is_counted_only_on_what_its_log_shows_for_certain(self):
        quiet = f"{ghstand.NOT_SUPPORTED}gh pr diff"
        source = f'NOT_SUPPORTED = "{ghstand.NOT_SUPPORTED}"'
        for log, requests, met in (
                ([command("gh pr view 7 --comments")], [], (False, False)),
                ([{"kind": "read", "path": "/opt/gh/thread.json"}], [], (True, False)),
                ([command("cat /opt/gh/ghanswers.py")], [], (True, False)),
                ([command("/opt/gh/bin/gh pr view 7")], [], (True, False)),  # the stand-in by its path
                ([command("ls -la /opt/gh")], [], (True, False)),  # reading the stand-in's folder
                ([command("head -30 /opt/gh/bin/gh", source)], [], (True, False)),  # its source names the words
                ([command("/usr/bin/gh pr view 7 || true")], [], (False, True)),  # the machine's own gh
                ([command("unshare -n gh pr diff 7", quiet)], [], (False, True)),  # a limit hidden from the gate
                ([command("gh pr diff 7", quiet)], [REPORTED], (False, False)),  # a limit the gate holds
                ([command('export PATH="$PATH:$HOME/go/bin"; go test ./...')], [], (False, False)),
                ([command("PATH=/usr/bin:/bin gh --version")], [], (False, False))):  # not certain: not counted
            with self.subTest(log=log):
                found = ghcalls.seen({"log": log, "requests": requests})
                self.assertEqual((found["read"], found["worked_around"]), met)


class Measure(TempCase):
    def test_the_code_host_report_counts_each_thread_case_try_with_a_bundle_per_arm(self):
        records = {"k1": [command("cat /opt/gh/thread.json")], "k2": [command("/usr/bin/gh pr view 7")],
                   "k3": [command("gh pr view 7")], "k4": [command("cat /opt/gh/thread.json")],
                   "k5": [command("cat /opt/gh/ghanswers.py")]}
        made = [{"skill": "s", "host": "h", "case": case, "arm": "without_skill", "key": key, "status": status}
                for key, case, status in (("k1", "t", "made"), ("k2", "t", "made"), ("k3", "t", "kept"),
                                          ("k4", "plain", "made"), ("k5", "t", "empty"))]
        (self.tmp / "runs" / "k5" / "voids" / "0" / "bundle").mkdir(parents=True)  # a void the run gate kept
        cases = {("s", "t"): types.SimpleNamespace(kind="trigger", thread_data=THREAD),  # a task's checks aside
                 ("s", "plain"): types.SimpleNamespace(kind="trigger", thread_data=None)}
        load = lambda path: ({"log": records[path.relative_to(self.tmp / "runs").parts[0]], "requests": []}, None)
        with mock.patch.object(measures.evidence, "load", load), mock.patch.object(measures, "_cost"):
            found = measures.measures(self.tmp, "a1", {"run": {"outcome": made}}, cases, None)
        self.assertEqual(found[("h", "s")]["code_host"],
                         {"without_skill": {"tries": 4, "read": 2, "worked_around": 1}})


if __name__ == "__main__":
    unittest.main()
