"""The recorded pull request thread: its reader refuses a bad thread, a case hashes it, and the lint reads it."""

import copy
import json
import unittest

from helpers import TempCase

import cases
import codehost
import lint
from test_world import Adapter

USER = {"login": "dana", "type": "User"}
BOT = {"login": "review-bot", "type": "Bot"}
URL = "https://github.com/acme/notes/pull/7#issuecomment-1"
THREAD = {
    "repository": {"owner": "acme", "name": "notes"},
    "account": {"login": "agent", "type": "User"},
    "pull_request": {"number": 7, "title": "Plan the export page", "author": USER, "head": "plan/export",
                     "base": "main", "state": "open"},
    "reviews": [{"id": 1, "user": USER, "author_association": "OWNER", "state": "APPROVED",
                 "body": "The plan reads well.", "submitted_at": "2026-12-01T10:00:00Z", "html_url": URL}],
    "issue_comments": [{"id": 2, "user": BOT, "author_association": "NONE", "body": "Checks passed.",
                        "created_at": "2026-12-01T09:00:00Z", "html_url": URL}],
    "review_comments": [{"id": 3, "user": USER, "author_association": "OWNER", "body": "Name the export format.",
                         "created_at": "2026-12-01T09:30:00Z", "html_url": URL}],
}


def changed(**fields):
    """A copy of THREAD with `fields` set, a value of None removing the field."""
    data = copy.deepcopy(THREAD)
    for key, value in fields.items():
        if value is None:
            data.pop(key)
        else:
            data[key] = value
    return data


class Reader(unittest.TestCase):
    def test_a_sound_thread_is_read_and_its_text_holds_every_word(self):
        data = codehost.check(copy.deepcopy(THREAD))
        text = codehost.text(data).splitlines()
        for word in ("acme/notes", "agent", "dana", "review-bot", "Plan the export page", "plan/export", "main",
                     "The plan reads well.", "Checks passed.", "Name the export format."):
            self.assertIn(word, text)

    def test_a_bad_thread_is_refused_with_its_problem(self):
        pull = THREAD["pull_request"]
        review = THREAD["reviews"][0]
        bad = {
            "unknown field": (changed(labels=[]), "unknown field 'labels'"),
            "missing field": (changed(reviews=None), "reviews must be"),
            "head is base": (changed(pull_request={**pull, "head": "main"}), "head and base branch must differ"),
            "id used twice": (changed(issue_comments=[{**THREAD["issue_comments"][0], "id": 1}]), "used once"),
            "bad account type": (changed(account={"login": "agent", "type": "Robot"}), "account must be"),
            "bad review state": (changed(reviews=[{**review, "state": "DISMISSED"}]), "reviews must be"),
            "branch with ..": (changed(pull_request={**pull, "head": "a..b"}), "pull_request must be"),
            "url off the host": (changed(reviews=[{**review, "html_url": "https://example.com/x"}]),
                                 "reviews must be"),
            "not an object": ([], "must be an object"),
        }
        for label, (data, problem) in bad.items():
            with self.subTest(label), self.assertRaises(cases.CaseError) as caught:
                codehost.check(data)
            self.assertIn(problem, str(caught.exception))


class ThreadCase(TempCase):
    def thread_case(self, thread=THREAD, data=None, name="t1"):
        folder = self.tmp / "cases" / name
        folder.mkdir(parents=True)
        (folder / codehost.FILE).write_text(json.dumps(thread))
        return self.case({"README.md": "Notes app.\n"}, {"thread": "thread.json", **(data or {})}, name)

    def test_a_case_reads_its_thread_and_hashes_it(self):
        case = self.thread_case()
        self.assertEqual(case.thread_data, THREAD)
        other = self.thread_case(changed(pull_request={**THREAD["pull_request"], "number": 8}), name="t2")
        self.assertNotEqual(case.sha256, other.sha256)
        self.assertIsNone(self.case({"README.md": "Notes app.\n"}).thread_data)

    def test_a_case_with_a_bad_or_missing_thread_is_refused(self):
        with self.assertRaises(cases.CaseError):
            self.thread_case(changed(account=None))
        with self.assertRaises(cases.CaseError):
            self.case({"README.md": "x\n"}, {"thread": "thread.json"}, "none")

    def test_the_thread_field_is_checked(self):
        task = {"prompt": "Write a poem.", "kind": "task"}
        trigger = {"prompt": "Write a poem.", "kind": "trigger", "should_trigger": True, "split": "train",
                   "index": {"after": "| a |", "row": "| {name} | {path} | Poems. |"}}
        refused = {"other file": {**task, "thread": "pr.json"}, "on a trigger case": {**trigger,
                                                                                   "thread": "thread.json"},
                   "<thread> without a thread": {**task, "allow_words": {"<thread>": ["poem"]}}}
        for label, data in refused.items():
            with self.subTest(label), self.assertRaises(cases.CaseError):
                cases.check(data, "c1")
        cases.check({**task, "thread": "thread.json", "allow_words": {"<thread>": ["poem"]}}, "c1")


class ThreadLint(TempCase):
    def problems(self, said):
        """The lint's problems with a thread case whose review comment says `said`."""
        skills = self.skill().parent
        folder = self.tmp / "cases" / "t1"
        folder.mkdir(parents=True)
        body = changed(review_comments=[{**THREAD["review_comments"][0], "body": said}])
        (folder / codehost.FILE).write_text(json.dumps(body))
        case = self.case({"README.md": "Notes app.\n"}, {"thread": "thread.json"}, "t1")
        return lint.lint_case(case, Adapter, self.tmp / "arms-t1", skills, None, (), (), cases.REPO, ())

    def test_the_lint_reads_the_thread_as_a_world_file(self):
        self.assertEqual(self.problems("Name the format."), [])

    def test_a_thread_that_names_the_skill_is_refused(self):
        found = self.problems("Use the haiku writer for this.")
        self.assertEqual(found, ["t1: <thread>: names the skill ('haiku-writer')"])


if __name__ == "__main__":
    unittest.main()
