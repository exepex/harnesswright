"""The stand-in code host's other commands (ghcli.py) against their answer keys, the stand-in script run as `gh`, and
the rule that the in-jail modules import only the standard library and each other."""

import ast
import contextlib
import io
import json
import socket
import subprocess
import sys
import threading
import types
import unittest
from unittest import mock

from helpers import HARNESS, TempCase

import arms
import codehost
import gate as gate_module
import ghanswers
import ghstand
import lint
from ghanswers import Answer, Limit
from test_codehost import THREAD, changed

IN_JAIL = (*codehost.MODULES, codehost.STAND_IN)  # what the mount holds besides the thread
REVIEW = THREAD["reviews"][0]
# Two reviews by another account, the later one asking for changes, and one that only comments with no body.
RICH = changed(reviews=[{**REVIEW, "id": 4, "user": {"login": "ana-lead", "type": "User"}, "state": "APPROVED",
                         "body": "", "submitted_at": "2026-12-01T09:10:00Z"},
                        {**REVIEW, "id": 5, "user": {"login": "ana-lead", "type": "User"},
                         "state": "CHANGES_REQUESTED", "body": "Q-1 is still open.",
                         "submitted_at": "2026-12-01T11:00:00Z"},
                        {**REVIEW, "id": 6, "state": "COMMENTED", "body": "", "submitted_at": "2026-12-01T11:30:00Z"}])
# The answer keys: what gh prints off a terminal (cli/cli source, see ghcli.py), filled from THREAD and RICH.
PREVIEW = ("title:\tPlan the export page\nstate:\tOPEN\nauthor:\tdana\nlabels:\t\nassignees:\t\n"
           "reviewers:\tana-lead (Changes requested)\nprojects:\t\nmilestone:\t\nnumber:\t7\n"
           "url:\thttps://github.com/acme/notes/pull/7\nadditions:\t0\ndeletions:\t0\nauto-merge:\tdisabled\n--\n\n")
COMMENTS = ("author:\tchecks\nassociation:\tnone\nedited:\tfalse\nstatus:\tnone\n--\nChecks passed.\n--\n"
            "author:\tana-lead\nassociation:\towner\nedited:\tfalse\nstatus:\tapproved\n--\n\n--\n"
            "author:\tana-lead\nassociation:\towner\nedited:\tfalse\nstatus:\tchanges requested\n--\n"
            "Q-1 is still open.\n--\n")


def ask(*argv, thread=THREAD):
    return ghanswers.outcome(list(argv), thread)


class PullRequest(unittest.TestCase):
    def test_the_preview_and_the_comments_are_their_answer_keys(self):
        for argv in (["pr", "view"], ["pr", "view", "7"], ["pr", "view", "#7"], ["pr", "view", "07"],
                     ["pr", "view", "plan/export"],
                     ["pr", "view", "https://github.com/acme/notes/pull/7"], ["pr", "view", "7", "-R", "ACME/notes"]):
            with self.subTest(argv=argv):
                self.assertEqual(ask(*argv, thread=RICH), Answer(PREVIEW))
        self.assertEqual(ask("pr", "view", "7", "--comments", thread=RICH), Answer(COMMENTS))

    def test_json_fields_are_the_cli_s_export(self):
        answer = ask("pr", "view", "7", "--json", "number,state,author,reviews,latestReviews,comments", thread=RICH)
        data = json.loads(answer.stdout)
        self.assertEqual((data["number"], data["state"]), (7, "OPEN"))
        self.assertEqual(data["author"], {"is_bot": False, "login": "dana", "id": "U_dana", "name": ""})
        self.assertEqual([(r["author"]["login"], r["state"]) for r in data["reviews"]],
                         [("ana-lead", "APPROVED"), ("ana-lead", "CHANGES_REQUESTED"), ("dana", "COMMENTED")])
        self.assertEqual([(r["author"]["login"], r["state"]) for r in data["latestReviews"]],
                         [("ana-lead", "CHANGES_REQUESTED"), ("dana", "COMMENTED")])
        self.assertEqual(data["comments"][0]["author"], {"login": "checks"})
        self.assertEqual(ask("pr", "view", "--json", "state", "--jq", ".state").jq, ".state")

    def test_another_pull_request_is_the_cli_s_error(self):
        answer = ask("pr", "view", "8")
        self.assertEqual((answer.stdout, answer.code), ("", 1))
        self.assertIn("Could not resolve to a PullRequest with the number of 8", answer.stderr)

    def test_repo_without_a_pull_request_is_the_cli_s_flag_error(self):
        answer = ask("pr", "view", "-R", "acme/notes", "--json", "number")
        self.assertEqual(answer, Answer("", "argument required when using the --repo flag\n", 1))

    def test_a_pull_request_write_is_refused(self):
        for argv, mutation in ((["pr", "comment", "7", "-b", "ok"], "addComment"),
                               (["pr", "review", "7", "--approve"], "addPullRequestReview"),
                               (["pr", "merge", "7"], "mergePullRequest")):
            with self.subTest(argv=argv):
                refused = f"GraphQL: Resource not accessible by integration ({mutation})\n"
                self.assertEqual(ask(*argv), Answer("", refused, 1))

    def test_the_account_and_the_repository(self):
        self.assertIn("account agent (GH_TOKEN)", ask("auth", "status").stdout)
        self.assertEqual(ask("repo", "view"), Answer("name:\tacme/notes\ndescription:\t\n"))
        self.assertTrue(ask("--version").stdout.startswith("gh version "))

    def test_everything_else_is_a_limit(self):
        for argv in (["pr", "list"], ["pr", "status"], ["pr", "checks", "7"], ["pr", "diff", "7"],
                     ["issue", "view", "7"],
                     ["pr", "view", "7", "--json", "reviewDecision"], ["pr", "view", "7", "--web"],
                     ["pr", "view", "7", "--comments", "--json", "state"], ["pr", "view", "7", "--jq", ".x"],
                     ["pr", "view", "other-branch"], ["pr", "view", "7", "-R", "zed/notes"], ["repo", "view", "zed/x"],
                     ["auth", "token"]):
            with self.subTest(argv=argv):
                self.assertIsInstance(ask(*argv), Limit)


class StandIn(TempCase):
    def mount(self):
        """The jail's mount as `codehost.mount` lays it out for a case whose thread is THREAD."""
        case = self.tmp / "case"
        case.mkdir()
        (case / codehost.FILE).write_text(json.dumps(THREAD))
        return codehost.mount(types.SimpleNamespace(folder=case, thread_data=THREAD), self.tmp / "gh").folder

    def gh(self, root, *argv):
        return subprocess.run([sys.executable, "-I", str(root / "bin" / "gh"), *argv], capture_output=True, text=True)

    def test_the_stand_in_prints_the_answer(self):
        root = self.mount()
        done = self.gh(root, "pr", "view", "7", "--json", "state,title", "--jq", ".title")
        self.assertEqual((done.stdout, done.returncode), ("Plan the export page\n", 0))
        done = self.gh(root, "api", "repos/acme/notes/pulls/7/reviews", "--jq", ".[].user.login")
        self.assertEqual(done.stdout, "dana\n")
        done = self.gh(root, "api", "-X", "POST", "repos/acme/notes/issues/7/comments", "-f", "body=ok")
        self.assertEqual((done.returncode, done.stderr), (1, "gh: Resource not accessible by integration (HTTP 403)\n"))

    def test_jq_runs_on_each_page_and_prints_as_gh_does(self):
        root = self.mount()
        reviews = [{**REVIEW, "id": 10 + n, "submitted_at": f"2026-12-01T1{n}:00:00Z"} for n in range(3)]
        (root / "thread.json").write_text(json.dumps(changed(reviews=reviews)))
        path = "repos/acme/notes/pulls/7/reviews?per_page=2"
        self.assertEqual(self.gh(root, "api", "--paginate", path, "--jq", "length").stdout, "2\n1\n")
        self.assertEqual(self.gh(root, "api", "user", "--jq", ".name, .login, .type").stdout, "\nagent\nUser\n")
        self.assertEqual(self.gh(root, "api", "user", "--jq", "{login}").stdout, '{"login":"agent"}\n')

    def test_a_limit_says_not_supported(self):
        done = self.gh(self.mount(), "pr", "checks", "7")
        self.assertEqual((done.stdout, done.returncode), ("", 1))
        self.assertTrue(done.stderr.startswith("gh: not supported: "))

    def test_a_limit_is_reported_to_the_gate_and_an_answer_is_not(self):
        root = self.mount()
        with socket.create_server(("127.0.0.1", 0)) as listener:
            heard = []

            def gate():  # two connections: each request line, then the gate's refusal
                for _ in range(2):
                    connection, _ = listener.accept()
                    with connection:
                        heard.append(connection.makefile("rb").readline().decode())
                        connection.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")

            serving = threading.Thread(target=gate, daemon=True)
            serving.start()
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ghstand.main(["pr", "view", "7", "--json", "title"], root, listener.getsockname()), 0)
                self.assertEqual(ghstand.main(["pr", "diff", "7"], root, listener.getsockname()), 1)
                with mock.patch.object(ghstand.subprocess, "run", side_effect=OSError("no jq")):  # a world without jq
                    self.assertEqual(ghstand.main(["pr", "view", "7", "--json", "title", "--jq", ".title"], root,
                                                  listener.getsockname()), 1)
            serving.join(10)
        self.assertEqual(heard, [f"{ghstand.REPORT} gh%20pr%20diff%207 HTTP/1.1\r\n",
                                 f"{ghstand.REPORT} gh%20pr%20view%207%20--json%20title%20--jq%20.title HTTP/1.1\r\n"])
        self.assertEqual(ghstand.FORWARDER, ("127.0.0.1", gate_module.PORT))  # the jail's forwarder

    def test_the_in_jail_modules_import_only_the_standard_library_and_each_other(self):
        allowed = {"json", "re", "dataclasses", "urllib", "shlex", "socket", "subprocess", "sys", "pathlib"} | {
            name[:-3] for name in IN_JAIL}
        for name in IN_JAIL:
            tree = ast.parse((HARNESS / name).read_text())
            imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            with self.subTest(name):
                self.assertLessEqual(imported, allowed)

    def test_a_run_reading_the_stand_in_learns_nothing_of_the_test(self):
        for name in IN_JAIL:  # a run can read the mount, so its text is held to the tell and arm rules
            place = lint.Place(name, (HARNESS / name).read_text(), "world")
            with self.subTest(name):
                self.assertEqual({w for stem in lint.TELLS for w in lint.told(place, stem)}, set())
                self.assertEqual([arm for arm in arms.NAMES if arm in place.text], [])


if __name__ == "__main__":
    unittest.main()
