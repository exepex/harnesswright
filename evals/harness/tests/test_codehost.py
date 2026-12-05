"""The recorded pull request thread: its reader refuses a bad thread, a case hashes it, and the lint reads it."""

import copy
import json
import unittest

from helpers import TempCase

import cases
import codehost
import lint
import world
from test_world import AGENTS, INDEX, Adapter

USER = {"login": "dana", "type": "User"}
BOT = {"login": "checks[bot]", "type": "Bot"}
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

# What a thread case declares besides its thread: a commit for its pull request, and jq for `gh --jq`.
PULLED = {"thread": "thread.json", "commits": [{"message": "Add the notes app", "paths": ["README.md"]}],
          "tools": ["jq"]}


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
        for word in ("acme/notes", "agent", "dana", "checks[bot]", "Plan the export page", "plan/export", "main",
                     "The plan reads well.", "Checks passed.", "Name the export format.", URL, "APPROVED"):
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
            "a time that is not one": (changed(reviews=[{**review, "submitted_at": "2026-99-99T99:99:99Z"}]),
                                       "reviews must be"),
            "an unpadded time": (changed(reviews=[{**review, "submitted_at": "2026-1-1T1:0:0Z"}]), "reviews must be"),
            "empty branch part": (changed(pull_request={**pull, "head": "a//b/"}), "pull_request must be"),
            "a user named as a bot": (changed(account={"login": "agent[bot]", "type": "User"}), "account must be"),
            "a bot not named as one": (changed(account={"login": "agent", "type": "Bot"}), "account must be"),
            "an empty comment": (changed(issue_comments=[{**THREAD["issue_comments"][0], "body": ""}]),
                                 "issue_comments must be"),
        }
        for label, (data, problem) in bad.items():
            with self.subTest(label), self.assertRaises(cases.CaseError) as caught:
                codehost.check(data)
            self.assertIn(problem, str(caught.exception))


    def test_an_empty_approval_and_a_bot_s_login_are_read(self):
        review = {**THREAD["reviews"][0], "body": ""}
        bot = {"login": "review-bot[bot]", "type": "Bot"}
        codehost.check(changed(reviews=[review], issue_comments=[{**THREAD["issue_comments"][0], "user": bot}]))


class ThreadCase(TempCase):
    def thread_case(self, thread=THREAD, data=None, name="t1"):
        folder = self.tmp / "cases" / name
        folder.mkdir(parents=True)
        (folder / codehost.FILE).write_text(json.dumps(thread))
        return self.case({"README.md": "Notes app.\n"}, {**PULLED, **(data or {})}, name)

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
            self.case({"README.md": "x\n"}, PULLED, "none")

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
        cases.check({**task, **PULLED, "allow_words": {"<thread>": ["poem"]}}, "c1")


class ThreadWorld(TempCase):
    """A thread case's world is the pull request's clone: base, head checked out, and the origin remote."""

    def git(self, folder, *args):
        return world._git(folder, *args).strip()

    def test_the_world_is_the_pull_request_s_clone_and_both_arms_are_proved(self):
        folder = self.tmp / "cases" / "t1"
        folder.mkdir(parents=True)
        (folder / codehost.FILE).write_text(json.dumps(THREAD))
        commits = [{"message": "Add the notes app", "paths": ["README.md"]},
                   {"message": "Plan the export page", "paths": ["docs/plan.md"]}]
        case = self.case({"README.md": "Notes app.\n", "AGENTS.md": AGENTS, "docs/plan.md": "# Export\n"},
                         {"thread": "thread.json", "commits": commits, "tools": ["jq"], "index": INDEX}, "t1")
        skills = self.skill().parent
        base = world.build(case, Adapter, self.tmp / "base", skills)
        other = world.build(case, Adapter, self.tmp / "with", skills, True)
        world.prove(case, Adapter, base, other, skills)
        for arm in (base.path, other.path):
            with self.subTest(arm=arm.name):
                self.assertEqual(self.git(arm, "branch", "--show-current"), "plan/export")
                self.assertEqual(self.git(arm, "log", "--format=%s", "main").splitlines(),
                                 [world.SETUP_MESSAGE, "Add the notes app"])
                self.assertEqual(self.git(arm, "log", "--format=%s", "main..HEAD"), "Plan the export page")
                self.assertEqual(self.git(arm, "diff", "--name-only", "origin/main...HEAD"), "docs/plan.md")
                self.assertEqual(self.git(arm, "remote", "get-url", "origin"), "https://github.com/acme/notes.git")
                self.assertEqual(self.git(arm, "rev-parse", "origin/plan/export"), self.git(arm, "rev-parse", "HEAD"))
                self.assertEqual(self.git(arm, "rev-parse", "--abbrev-ref", "@{upstream}"), "origin/plan/export")
                self.assertEqual(self.git(arm, "symbolic-ref", "refs/remotes/origin/HEAD"), "refs/remotes/origin/main")
        plain = self.case({"README.md": "Notes app.\n"}, {"commits": commits[:1]}, "plain")
        built = world.build(plain, Adapter, self.tmp / "plain", skills).path  # any other case: main, no remote
        self.assertEqual((self.git(built, "branch", "--show-current"), self.git(built, "remote")), ("main", ""))

    def test_the_pull_request_s_commit_may_not_touch_what_the_harness_sets_up(self):
        folder = self.tmp / "cases" / "t2"
        folder.mkdir(parents=True)
        (folder / codehost.FILE).write_text(json.dumps(THREAD))
        commits = [{"message": "Add the notes app", "paths": ["README.md"]},
                   {"message": "Add the rules", "paths": ["AGENTS.md"]}]  # the index file, edited by the setup
        case = self.case({"README.md": "Notes app.\n", "AGENTS.md": AGENTS},
                         {"thread": "thread.json", "commits": commits, "tools": ["jq"], "index": INDEX}, "t2")
        with self.assertRaisesRegex(cases.CaseError, r"names \['AGENTS.md'\], which the harness sets up"):
            world.build(case, Adapter, self.tmp / "base2", self.skill().parent)

    def test_a_thread_case_needs_commits_and_jq(self):
        task = {"prompt": "Review the plan.", "kind": "task", "thread": "thread.json"}
        commits = [{"message": "Plan", "paths": ["a.md"]}]
        for data in ({**task, "tools": ["jq"]}, {**task, "commits": commits}, {**task, "commits": commits, "tools": 5}):
            with self.subTest(data=data), self.assertRaisesRegex(cases.CaseError, "a thread case needs commits"):
                cases.check(data, "c1")
        cases.check({**task, "commits": commits, "tools": ["jq"]}, "c1")

    def test_the_mount_lays_out_the_stand_in_and_the_case_s_own_thread(self):
        case = self.thread_case()
        mounted = codehost.mount(case, self.tmp / "gh")
        self.assertEqual(sorted(mounted.entries), sorted(["bin", "bin/gh", codehost.FILE, *codehost.MODULES]))
        self.assertTrue(mounted.entries["bin/gh"].endswith(" x"))  # the run calls it as `gh`
        self.assertEqual((mounted.folder / codehost.FILE).read_bytes(), (case.folder / codehost.FILE).read_bytes())
        self.assertEqual((mounted.folder / "bin" / "gh").read_bytes(), (codehost.HARNESS / "ghstand.py").read_bytes())
        self.assertIsNone(codehost.mount(self.case({"README.md": "Notes app.\n"}, name="plain"), self.tmp / "no"))
        self.assertFalse((self.tmp / "no").exists())


class ThreadLint(TempCase):
    """The lint as a round runs it: the case in a repository's `evals/`, and the eval text read from that repository."""

    SAID = "Name the export format in the plan before the review is done."  # long enough to be eval text

    def thread_case(self, said, url=URL, name="t1"):
        folder = self.tmp / "repo" / "evals" / "skills" / "haiku-writer" / "cases" / name
        (folder / "world").mkdir(parents=True)
        (folder / "world" / "README.md").write_text("Notes app.\n")
        (folder / "case.json").write_text(json.dumps({"prompt": "Review pull request 7.", "kind": "task", **PULLED}))
        body = changed(review_comments=[{**THREAD["review_comments"][0], "body": said, "html_url": url}])
        (folder / codehost.FILE).write_text(json.dumps(body))
        return folder

    def problems(self, said, url=URL, name="t1"):
        """The lint's problems with a thread case whose review comment says `said` at `url`."""
        skills = self.skill().parent
        case = cases.Case(self.thread_case(said, url, name), "haiku-writer")
        kit, data = lint.eval_texts(self.tmp / "repo")
        return lint.lint_case(case, Adapter, self.tmp / f"arms-{name}", skills, None, (), kit, cases.REPO, data)

    def test_the_lint_reads_the_thread_as_world_text_not_eval_text(self):
        self.assertEqual(self.problems(self.SAID), [])

    def test_a_thread_that_names_the_skill_is_refused(self):
        named = "t1: <thread>: names the skill ('haiku-writer')"
        self.assertEqual(self.problems("Use the haiku writer for this."), [named])
        url = "https://github.com/acme/haiku-writer/pull/7#issuecomment-1"
        self.assertEqual(self.problems("Fine.", url, "t2"), [named.replace("t1", "t2")])

    def test_a_golden_may_quote_its_thread(self):
        folder = self.thread_case(self.SAID)
        golden = json.dumps({"log": [{"text": self.SAID}]})
        self.assertEqual(lint.golden_said(folder, golden, "haiku-writer"), [])


if __name__ == "__main__":
    unittest.main()
