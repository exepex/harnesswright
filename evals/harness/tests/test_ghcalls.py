"""The limit void reads only what the stand-in reported through the gate: a call it really got and did not answer."""

import unittest

from test_codehost import THREAD

import ghcalls
import ghstand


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


if __name__ == "__main__":
    unittest.main()
