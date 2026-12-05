"""What a round reads from the repository (doc 11, Rounds, results and labels): the commit it is planned at, the
hash of the files git tracks in a folder, a skill's hash and upstream, and a previous version of a skill.

One rule: every input a round hashes is read from git-tracked files, through these readers alone, so the round can
be recomputed from the repository at its commit.

Standard library only.
"""

import contextlib
import os
import re
import subprocess
import tempfile
from pathlib import Path

import manifest
import skills
from cases import REPO, CaseError

COMMIT = re.compile(r"[0-9a-f]{40}")


class RoundError(RuntimeError):
    """A plan or a round that cannot go on, with the reason. The round stops."""


def tracked_digest(folder):
    """The manifest digest of the files git tracks under `folder`, each a regular file in real folders, by the
    entries the world builder copies: contents and the executable bit."""
    folder = Path(folder)
    found = {}
    for rel in skills.tracked(folder):
        skills.tracked_file(folder, rel)  # a regular file in real folders, never a link
        found[rel] = manifest.entry(folder / rel)
    return manifest.digest(found)


def skill(repo, name):
    """{"sha256", "source", "upstream"} of the skill `name`: the hash of its tracked files, the upstream source its
    metadata names, and the hash of the copy of that source stored under `evals/skills/NAME/upstream/`, or None
    when there is none."""
    known = skills.folders(repo)
    if name not in known:
        raise RoundError(f"no skill named {name!r} in the repository")
    _, meta = skills.skill_files(known[name], name)
    upstream = Path(repo) / "evals" / "skills" / name / "upstream"
    return {"sha256": tracked_digest(known[name]),
            "source": (meta.get("metadata") or {}).get("source"),
            "upstream": tracked_digest(upstream) if upstream.is_dir() and not upstream.is_symlink() else None}


@contextlib.contextmanager
def previous(repo, name, at, sha256=None):
    """The folder of the skill `name` as commit `at` holds it, the one `skills.folders` reads there, in a scratch
    worktree of `repo` that is removed afterwards. It is read as the version under test is (`skills.skill_files`),
    so a version a run could not install is refused here. With `sha256`, its tracked files must hash to it, as the
    manifest recorded. The one place a previous version is read: at plan time, by the lint gate and for every run."""
    if not COMMIT.fullmatch(at or ""):
        raise RoundError(f"{at!r}: a previous version is named by its full commit")
    with tempfile.TemporaryDirectory(prefix="hw-previous-") as scratch:
        tree = Path(scratch) / "tree"
        # No hooks: the repository's own post-checkout hook would run outside any jail and could change the tree.
        _git(repo, "-c", f"core.hooksPath={os.devnull}", "worktree", "add", "--detach", "--quiet", str(tree),
             f"{at}^{{commit}}")
        try:
            known = skills.folders(tree)
            if name not in known:
                raise RoundError(f"commit {at} holds no skill named {name!r}")
            try:
                skills.skill_files(known[name], name)
            except CaseError as error:
                raise RoundError(f"{name} at {at}: {error}") from None
            found = tracked_digest(known[name])
            if sha256 is not None and found != sha256:
                raise RoundError(f"{name} at {at} hashes to {found}, not the manifest's {sha256}")
            yield known[name], {"commit": at, "path": known[name].relative_to(tree).as_posix(), "sha256": found}
        finally:  # removed even when the read failed; a removal that fails never hides why the read did
            _git(repo, "worktree", "remove", "--force", str(tree), check=False)


def _git(repo, *args, check=True):
    done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True,
                          env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.devnull,
                               "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
    if done.returncode != 0 and check:
        raise RoundError(f"{repo}: git {args[0]} failed: {done.stderr.strip()}")
    return done.stdout


def commit(repo=REPO):
    """The commit the working tree is at. The tree must be clean, nothing changed and nothing untracked, so that
    commit holds every input the manifest hashes and the round can be recomputed from the repository alone."""
    changed = _git(repo, "status", "--porcelain", "--untracked-files=all").splitlines()
    if changed:
        raise RoundError(f"{repo}: a round is planned from a clean tree; changed or untracked: "
                         f"{', '.join(line[3:] for line in changed[:10])}")
    return _git(repo, "rev-parse", "HEAD").strip()
