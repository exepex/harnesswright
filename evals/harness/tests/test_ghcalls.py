"""The `gh` calls a run's commands make, as the shell would run them, and the limit void: the stand-in's one decider
says what is a limit."""

import unittest

from test_codehost import THREAD

import ghcalls


class Calls(unittest.TestCase):
    def test_each_gh_call_is_found_where_the_shell_would_run_it(self):
        for command, found in (
                ("gh pr view 7 --json title --jq .title > seen.txt", [["pr", "view", "7", "--json", "title", "--jq",
                                                                       ".title"]]),
                ("cd x && gh api repos/o/n/pulls/7 2>/dev/null | head", [["api", "repos/o/n/pulls/7"]]),
                ("echo $(gh pr view 7); GH_PAGER= gh pr view 7 --comments", [["pr", "view", "7"],
                                                                             ["pr", "view", "7", "--comments"]]),
                ("if true; then gh pr checks 7; fi", [["pr", "checks", "7"]]),
                ("gh pr view 7\n/usr/bin/gh pr diff 7", [["pr", "view", "7"], ["pr", "diff", "7"]]),
                ("gh api -H 'Accept: x' repos/o/n 2>&1", [["api", "-H", "Accept: x", "repos/o/n"]]),
                ("gh pr comment 7 --body 'a | b; c'", [["pr", "comment", "7", "--body", "a | b; c"]]),
                ("env gh auth status &>out", [["auth", "status"]]),
                ("gh pr comment 7 --body '' && gh pr view 7", [["pr", "comment", "7", "--body", ""],
                                                               ["pr", "view", "7"]]),
                ("echo gh pr diff 7", []),  # an argument, never a call
                ("gh pr diff '7", [])):  # an open quote: the shell runs nothing
            with self.subTest(command=command):
                self.assertEqual(ghcalls.calls(command), found)


class Limit(unittest.TestCase):
    def log(self, *commands):
        return [{"kind": "message", "text": "gh pr diff 7"}] + [
            {"kind": "command", "command": c, "exit_code": 0, "output": ""} for c in commands]

    def test_the_first_call_the_stand_in_does_not_answer_voids_the_run(self):
        log = self.log("gh pr view 7 --comments", "gh pr comment 7 --body ok", "gh pr diff 7 | head", "gh pr checks 7")
        self.assertEqual(ghcalls.limit(log, THREAD), "gh pr diff 7")

    def test_answers_and_refusals_are_no_limit_and_a_run_without_a_thread_has_none(self):
        log = self.log("gh pr view 7 --json title", "gh pr review 7 --approve", "gh pr view 8", "gh --version")
        self.assertIsNone(ghcalls.limit(log, THREAD))
        self.assertIsNone(ghcalls.limit(self.log("gh pr diff 7"), None))


if __name__ == "__main__":
    unittest.main()
