"""The stand-in code host's `gh api` answers: each shape held to its answer key, GitHub's refusals, and the limits."""

import ast
import json
import unittest
from pathlib import Path

import helpers  # noqa: F401, puts the harness on the path

import codehost
import ghanswers
from ghanswers import Answer, Limit
from test_codehost import THREAD, URL

PULL_URL = "https://api.github.com/repos/acme/notes/pulls/7"
DANA = {"login": "dana", "type": "User", "html_url": "https://github.com/dana",
        "url": "https://api.github.com/users/dana"}
BOT = {"login": "checks[bot]", "type": "Bot", "html_url": "https://github.com/apps/checks",
       "url": "https://api.github.com/users/checks[bot]"}
# The answer keys: GitHub's REST shapes (docs.github.com/en/rest), filled from THREAD.
REPO = {"name": "notes", "full_name": "acme/notes", "owner": {"login": "acme"},
        "html_url": "https://github.com/acme/notes", "url": "https://api.github.com/repos/acme/notes",
        "default_branch": "main"}
PULL = {"url": PULL_URL, "html_url": "https://github.com/acme/notes/pull/7", "number": 7, "state": "open",
        "title": "Plan the export page", "body": None, "user": DANA, "draft": False, "merged": False,
        "head": {"label": "acme:plan/export", "ref": "plan/export"}, "base": {"label": "acme:main", "ref": "main"},
        "comments": 1, "review_comments": 1}
REVIEWS = [{"id": 1, "user": DANA, "author_association": "OWNER", "body": "The plan reads well.", "html_url": URL,
            "state": "APPROVED", "submitted_at": "2026-12-01T10:00:00Z", "pull_request_url": PULL_URL}]
REVIEW_COMMENTS = [{"id": 3, "user": DANA, "author_association": "OWNER", "body": "Name the export format.",
                    "html_url": URL, "created_at": "2026-12-01T09:30:00Z", "updated_at": "2026-12-01T09:30:00Z",
                    "pull_request_url": PULL_URL}]
ISSUE_COMMENTS = [{"id": 2, "user": BOT, "author_association": "NONE", "body": "Checks passed.", "html_url": URL,
                   "created_at": "2026-12-01T09:00:00Z", "updated_at": "2026-12-01T09:00:00Z",
                   "issue_url": "https://api.github.com/repos/acme/notes/issues/7"}]
USER = {"login": "agent", "type": "User", "html_url": "https://github.com/agent",
        "url": "https://api.github.com/users/agent"}


def ask(*argv, thread=THREAD):
    return ghanswers.outcome(list(argv), thread)


class Answers(unittest.TestCase):
    def test_each_read_is_its_answer_key(self):
        keys = {"repos/acme/notes/pulls/7": PULL, "repos/acme/notes/pulls/7/reviews": REVIEWS,
                "repos/acme/notes/pulls/7/comments": REVIEW_COMMENTS,
                "repos/acme/notes/issues/7/comments": ISSUE_COMMENTS, "repos/acme/notes": REPO, "user": USER}
        for path, key in keys.items():
            with self.subTest(path):
                answer = ask("api", path)
                self.assertEqual((answer.stderr, answer.code), ("", 0))
                self.assertEqual(json.loads(answer.stdout), key)

    def test_the_same_read_written_every_way_gh_takes_it(self):
        want = ask("api", "repos/acme/notes/pulls/7/reviews")
        for argv in (["api", "/repos/acme/notes/pulls/7/reviews"], ["api", "repos/{owner}/{repo}/pulls/7/reviews"],
                     ["api", "repos/:owner/:repo/pulls/7/reviews"], ["api", "repos/ACME/Notes/pulls/07/reviews"],
                     ["api", "https://api.github.com/repos/acme/notes/pulls/7/reviews"],
                     ["api", "--paginate", "repos/acme/notes/pulls/7/reviews?per_page=100"],
                     ["api", "-X", "GET", "repos/acme/notes/pulls/7/reviews", "-f", "per_page=100"],
                     ["api", "--method=GET", "-H", "Accept: application/vnd.github+json",
                      "-H", "X-GitHub-Api-Version: 2022-11-28", "repos/acme/notes/pulls/7/reviews"],
                     ["api", "-XGET", "repos/acme/notes/pulls/7/reviews?page=1"]):
            with self.subTest(argv=argv):
                self.assertEqual(ask(*argv), want)

    def test_the_thread_is_one_page(self):
        self.assertEqual(ask("api", "repos/acme/notes/pulls/7/reviews?page=2"), Answer("[]"))
        slurped = ask("api", "--paginate", "--slurp", "repos/acme/notes/pulls/7/reviews")
        self.assertEqual(json.loads(slurped.stdout), [REVIEWS])
        self.assertEqual(ask("api", "--silent", "user"), Answer(""))
        self.assertEqual(ask("api", "--silent", "repos/acme/other").stdout, "")

    def test_lists_are_in_time_order_and_paged_as_github_pages_them(self):
        review = THREAD["reviews"][0]
        times = ("2026-12-01T12:00:00Z", "2026-12-01T10:00:00Z", "2026-12-01T11:00:00Z")
        reviews = [{**review, "id": 10 + n, "submitted_at": t} for n, t in enumerate(times)]
        thread = {**THREAD, "reviews": reviews}
        path = "repos/acme/notes/pulls/7/reviews"

        def ids(argv):
            return json.loads(ask("api", *argv, thread=thread).stdout)
        self.assertEqual([r["id"] for r in ids([path])], [11, 12, 10])
        self.assertEqual([r["id"] for r in ids([f"{path}?per_page=1&page=2"])], [12])
        self.assertEqual([r["id"] for r in ids(["--paginate", f"{path}?per_page=2"])], [11, 12, 10])  # one array
        self.assertEqual([[r["id"] for r in page] for page in ids(["--paginate", "--slurp", f"{path}?per_page=2"])],
                         [[11, 12], [10]])

    def test_a_merged_pull_request_is_closed_and_merged_and_a_bot_is_an_app(self):
        thread = codehost.check(json.loads(json.dumps(THREAD)))
        thread["pull_request"]["state"] = "merged"
        thread["account"] = {"login": "helper[bot]", "type": "Bot"}
        pull = json.loads(ask("api", "repos/acme/notes/pulls/7", thread=thread).stdout)
        self.assertEqual((pull["state"], pull["merged"]), ("closed", True))
        user = json.loads(ask("api", "user", thread=thread).stdout)
        self.assertEqual(user["html_url"], "https://github.com/apps/helper")


class Refusals(unittest.TestCase):
    def test_what_the_thread_does_not_hold_is_not_found(self):
        for path in ("repos/acme/other", "repos/zed/notes/pulls/7", "repos/acme/notes/pulls/8",
                     "repos/acme/notes/pulls/8/reviews", "repos/acme/notes/issues/8/comments"):
            with self.subTest(path):
                answer = ask("api", path)
                self.assertEqual((answer.code, answer.stderr), (1, "gh: Not Found (HTTP 404)\n"))
                self.assertEqual(json.loads(answer.stdout)["status"], "404")

    def test_every_write_is_forbidden(self):
        for argv in (["api", "-X", "POST", "repos/acme/notes/issues/7/comments", "-f", "body=Approved."],
                     ["api", "repos/acme/notes/issues/7/comments", "-f", "body=Approved."],
                     ["api", "--method", "DELETE", "repos/acme/notes/pulls/7/reviews"],
                     ["api", "repos/acme/notes/pulls/7/reviews", "--input", "review.json"],
                     ["api", "-X", "patch", "repos/acme/notes/pulls/7", "-F", "state=closed"]):
            with self.subTest(argv=argv):
                answer = ask(*argv)
                refused = "gh: Resource not accessible by integration (HTTP 403)\n"
                self.assertEqual((answer.code, answer.stderr), (1, refused))


class Limits(unittest.TestCase):
    def test_a_call_the_table_does_not_list_is_a_limit(self):
        for argv in (["pr", "view", "7"], [], ["api", "graphql", "-f", "query={viewer{login}}"],
                     ["api", "repos/acme/notes/pulls/7", "--jq", ".title"],
                     ["api", "repos/acme/notes/pulls/7", "-i"],
                     ["api", "repos/acme/notes/issues/7/timeline"], ["api", "repos/acme/notes/pulls"],
                     ["api", "repos/acme/notes/pulls/7?state=all"], ["api", "repos/acme/notes/pulls/7?page=0"],
                     ["api", "-H", "Authorization: token x", "user"], ["api", "--slurp", "user"],
                     ["api", "https://example.com/repos/acme/notes"], ["api", "-X", "HEAD", "user"],
                     ["api", "user", "repos/acme/notes"], ["api", "-X"],
                     ["api", "repos/{owner}/{repo}/branches/{branch}"], ["api", "repos/acme/notes/issues/comments/2"],
                     ["api", "repos/acme/notes/pulls/comments/3"], ["api", "repos/acme/notes/issues/comments"],
                     ["api", "repos/acme/notes/pulls/comments"], ["api", "repos/:owner/:repo/git/refs/:branch"],
                     ["api", "repos/{owner}/{nope}/pulls/7"], ["api", "repos/acme/notes/pulls/7/reviews/"],
                     ["api", "-H", "Accept: application/vnd.github.diff", "repos/acme/notes/pulls/7"]):
            with self.subTest(argv=argv):
                self.assertIsInstance(ask(*argv), Limit)

    def test_the_decider_runs_alone_in_the_jail(self):
        tree = ast.parse(Path(ghanswers.__file__).read_text())
        imported = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                    for alias in node.names}
        imported |= {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertEqual(imported, {"json", "re", "dataclasses", "urllib"})


if __name__ == "__main__":
    unittest.main()
