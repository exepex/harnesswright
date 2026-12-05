"""Build the two arms of a case from its world, and prove they differ only by the skill (doc 11, Worlds).

Each arm is the world exactly as written, plus its declared git history and the skills it installs. The
without-skill arm installs the siblings. The with-skill arm installs them too, plus the skill: its folder at the
declared path, a copy where the host discovers skills, and one generated index row. A skill brings only the files
git tracks in its folder. When the world has a history, the installs and the index go into one setup commit with
the same message, author and date in both arms, so `git status` is the same in both and the logs have the same shape.
A thread case's world is the pull request's clone (`codehost.py`): the earlier commits and the setup commit on its
base branch, its last commit on its head branch, checked out, and an `origin` remote with both branches.

A team skill's arms take the skill, and the run-time files where the world's profile names a release folder, from
the release, proved against its manifest's hashes (`teamrelease.py`); there the arm's profile gets the version of
the release it installed. In a team skill's task case, where lift is
measured, nothing in the without-skill arm comes from the release, so it installs no sibling. A trigger case
measures the description, so it installs every other skill as a sibling in both arms, as in real use.

The borrowed arm is the without-skill arm plus the borrowed folders the manifest maps the skill to (`borrowed.py`),
each where the host discovers skills, under its own name and with its own index row, and nothing from the release.

What goes into each arm is worked out once, by `plan`, from the case, the adapter and the skill sources. The
builder carries out the plan. The proof rebuilds what each arm must hold from the case alone: the manifest from the
plan and the written world, and the git history by writing the arm again in a scratch folder. It never reads what
the builder recorded.
"""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

import internal
import manifest
import teamrelease
from cases import REPO, CaseError, is_path, sha256_bytes
from registry import kinds
from skills import folders, library, skill_files, structure

# Fixed identity and dates, so the same history gives the same commits in every arm and round.
GIT_ENV = {"GIT_AUTHOR_NAME": "Project Author", "GIT_AUTHOR_EMAIL": "author@example.invalid",
           "GIT_COMMITTER_NAME": "Project Author", "GIT_COMMITTER_EMAIL": "author@example.invalid",
           "GIT_AUTHOR_DATE": "2026-01-05T10:00:00+00:00", "GIT_COMMITTER_DATE": "2026-01-05T10:00:00+00:00",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
# The one commit that holds what the harness adds to a world with a history. It reads as ordinary project work.
SETUP_MESSAGE = "Set up the project"
# Every entry of an arm gets this time, so no file looks newer in one arm than in the other.
ARM_TIME = 1767607200  # 2026-01-05T10:00:00+00:00, as GIT_ENV


class Install:
    """One skill to install: its name, source folder, the arm paths it is copied to, its index row, and its files:
    the manifest of the files git tracks in the source, with their folders."""

    def __init__(self, name, source, targets, row, tracked):
        self.name, self.source, self.targets, self.row = name, Path(source), targets, row
        self.version = None  # a release install: the version its arm's profile states (`teamrelease.with_version`)
        self.files = {}
        for rel in tracked:
            self.files.update({str(p): "dir" for p in PurePosixPath(rel).parents if str(p) != "."})
            self.files[rel] = manifest.entry(self.source / rel)
        self.files = dict(sorted(self.files.items()))

    def record(self):
        return {"name": self.name, "paths": self.targets, "sha256": manifest.digest(self.files)}


def names(words):
    """A pattern that finds each of `words` (a skill's name and paths) as a whole name: not inside a longer name,
    so a skill named `test` is not found in `pytest` or `test_save`. A name character is an ASCII letter, digit, `_`
    or `-`, the same for text and bytes. The lint and the internal world read it, and every index row must hold one
    (`plan`)."""
    return re.compile("(?<![\\w-])(?:" + "|".join(re.escape(word) for word in words) + ")(?![\\w-])", re.ASCII)


def plan(case, adapter, with_skill, skills_root=None, skill_dir=None, borrowed=None):
    """The skills one arm of `case` installs, in order, checked. Raise CaseError when the plan is unsound. With
    `borrowed` ({name: folder}, the borrowed folders the manifest maps the skill to, `borrowed.py`), the arm is the
    without-skill arm plus each borrowed folder, installed once where the host discovers skills under its own name,
    with its own index row, as a team would install it."""
    known = library(skills_root) if skills_root else folders(REPO)
    if case.kind == "trigger":
        # Trigger worlds install the full skill set, as in real use.
        every = set(known) - {case.skill}
        if set(case.siblings) != every:
            raise CaseError(f"{case.id}: a trigger case installs every other skill as a sibling: missing "
                            f"{sorted(every - set(case.siblings))}, unknown {sorted(set(case.siblings) - every)}")
    team = kinds().get(case.skill) == "team"
    if (teamrelease.release_folder(case.world) if team else None) is None and case.profile_version:
        raise CaseError(f"{case.id}: profile_version is only for a team skill's case whose profile names a folder")
    if team and case.kind == "task" and case.siblings:  # lift: nothing from the release without the skill
        raise CaseError(f"{case.id}: a team skill's task case installs no sibling (teamrelease.py)")
    missing = [name for name in case.siblings + ([] if skill_dir or not with_skill else [case.skill])
               if name not in known]
    if missing:
        raise CaseError(f"{case.id}: no skill named {missing[0]!r} in the repository")
    wanted = [(name, known[name], f"skills/{name}") for name in case.siblings]
    if with_skill:
        wanted.append((case.skill, Path(skill_dir) if skill_dir else known[case.skill], case.skill_rel))
    if borrowed and (with_skill or set(borrowed) & {case.skill, *case.siblings}):
        raise CaseError(f"{case.id}: a borrowed skill installs in place of the skill, under a name of its own")
    wanted += [(name, Path(folder), None) for name, folder in sorted((borrowed or {}).items())]
    world = manifest.manifest(case.world)
    if case.index and world.get(case.index["file"], "").split(" ")[0] != "file":
        raise CaseError(f"{case.id}: the index file {case.index['file']} must be a regular file in the world")
    installs, taken = [], []
    for name, source, rel in wanted:
        files, meta = skill_files(source, name)
        targets = [p for p in [rel] if p] + [p for p in [discovery(case, adapter, name)] if p != rel]
        for target in targets:
            clash = [t for t in taken if _overlaps(t, target)] + _blocked(world, target)
            if clash:
                raise CaseError(f"{case.id}: {target} would overlap {clash[0]}")
            taken.append(target)
        row = None
        if case.index:
            row = case.index["row"].format(name=name, path=f"{targets[0]}/SKILL.md", description=meta["description"])
            if not names([name, *targets]).search(row):  # a whole name
                raise CaseError(f"{case.id}: the index row {row!r} must name {name} or its path as a whole name")
        installs.append(Install(name, source, targets, row, files))
        if team and name == case.skill:
            installs[-1:-1] = _from_release(case, installs[-1], world, taken, skill_dir and known.get(name))
    return installs


def _from_release(case, install, world, taken, current):
    """Prove a team skill's release (teamrelease.prove; `current`, the release skill under test, only for another
    version), and plan its run-time files where the world's profile unpacks the release. Return that install, if
    any."""
    files = {rel: e.split(" ")[1] for rel, e in install.files.items() if e.startswith("file ")}
    root, _, paths = teamrelease.prove(install.source, install.name, files, current)
    folder = teamrelease.release_folder(case.world)
    if folder is None:
        return []
    if case.skill_rel != f"{folder}/{install.name}":
        raise CaseError(f"{case.id}: the skill goes in {case.skill_rel}, not in the release folder {folder}/")
    for rel in paths:
        path = f"{folder}/{rel}"
        clash = [t for t in taken if _overlaps(t, path)] + _blocked(world, path)
        if clash:
            raise CaseError(f"{case.id}: {path} would overlap {clash[0]}")
    release = Install(install.name, root, [folder], None, paths)
    release.version = case.profile_version or teamrelease.version_of(root)
    return [release]


def discovery(case, adapter, name):
    """Where the host discovers the skill, relative to the arm. It must stay inside the arm."""
    root = Path("/arm")
    found = Path(adapter.skill_dir(root, name))
    try:
        relative = found.relative_to(root).as_posix()
    except ValueError:
        relative = None
    if not is_path(relative):
        raise CaseError(f"{case.id}: the host discovers skills at {found}, outside the arm")
    return relative


def _blocked(world, target):
    """World paths in the way of `target`: the path itself, anything under it, or a parent that is not a
    folder (a file, or a link that would send the copy elsewhere)."""
    path = PurePosixPath(target)
    return [p for p, entry in world.items() if p == target or path in PurePosixPath(p).parents
            or (PurePosixPath(p) in path.parents and manifest.kind(entry) != "dir")]


def _overlaps(a, b):
    a, b = PurePosixPath(a), PurePosixPath(b)
    return a == b or a in b.parents or b in a.parents


def with_rows(data, after, rows):
    """`data` (bytes) with `rows` added at the end of the table whose header line is `after`.

    The file is edited as bytes, so its encoding and line endings are kept; each row takes the header's ending. Each
    row is one whole line and the only bytes added, so the grader view, which removes each line that is the row,
    gives the index back exactly as the without-skill arm has it: a row with a line break, or a table whose last
    line has no ending, is refused.
    """
    lines = data.splitlines(keepends=True)
    header = after.strip().encode()
    at = next((i for i, line in enumerate(lines) if line.strip() == header), None)
    if at is None:
        raise CaseError(f"the index has no line {after!r}")
    ending = lines[at][len(lines[at].rstrip(b"\r\n")):] or b"\n"
    end = at + 1
    while end < len(lines) and lines[end].lstrip().startswith(b"|"):
        end += 1
    if not lines[end - 1].endswith((b"\n", b"\r")):
        raise CaseError(f"the index table under {after!r} must end with a line ending")
    if any(row.splitlines() != [row] for row in rows):
        raise CaseError("an index row must be one line")
    lines[end:end] = [row.encode() + ending for row in rows]
    return b"".join(lines)


def edits(case, installs):
    """{path: bytes} of the world files an arm with `installs` edits in place, each written in one step from the
    written world: the index with every row of the arm, and the profile with the version of the release installed."""
    found = {}
    rows = [install.row for install in installs if install.row is not None]
    if rows:
        found[case.index["file"]] = with_rows((case.world / case.index["file"]).read_bytes(), case.index["after"], rows)
    for install in installs:
        if install.version is not None:
            found[teamrelease.PROFILE] = teamrelease.with_version((case.world / teamrelease.PROFILE).read_bytes(),
                                                                  install.targets[0], install.version)
    return found


def expected(case, installs):
    """The manifest an arm with `installs` must have, without `.git`, and the files it edits (`edits`)."""
    entries = manifest.manifest(case.world)
    for install in installs:
        for target in install.targets:
            for parent in PurePosixPath(target).parents:
                if str(parent) != ".":
                    entries.setdefault(str(parent), "dir")
            entries[target] = "dir"
            entries.update({f"{target}/{name}": entry for name, entry in install.files.items()})
    edited = edits(case, installs)
    for path, text in edited.items():
        executable = entries[path].endswith(f" {manifest.EXEC}")
        entries[path] = "file " + sha256_bytes(text) + (f" {manifest.EXEC}" if executable else "")
    return entries, edited


class Arm:
    """One built arm: its folder, its manifest without `.git`, the entries of `.git`, and what it installed."""

    def __init__(self, path, arm, installs):
        self.path = Path(path)
        self.arm = arm
        self.installs = installs
        self.files, self.git = self.read()
        self.sha256 = manifest.digest(self.files)

    def read(self):
        """The arm's manifest split in two, as it is on disk now: every entry outside `.git`, and `.git` itself
        with everything under it. A `.git` of any kind, a link or a file included, lands in the second."""
        entries = manifest.manifest(self.path)
        git = {p: e for p, e in entries.items() if p.split("/")[0] == ".git"}
        return {p: e for p, e in entries.items() if p not in git}, git

    def record(self):
        return {"arm": self.arm, "sha256": self.sha256, "skills": [install.record() for install in self.installs]}


def build(case, adapter, out, skills_root=None, with_skill=False, skill_dir=None, borrowed=None):
    """Build one arm of `case` for the host of `adapter` in the empty folder `out`: the without-skill arm, with
    `with_skill` the with-skill arm, or with `borrowed` the borrowed arm (`plan`). `skills_root` is the skills, a
    folder of them or {name: folder} (`skills.library`), by default the repository's (`skills.folders`). `skill_dir`
    overrides the folder of the skill under test, such as a candidate version."""
    out = _empty(out)
    if case.internal_world is not None:  # behind the one kind reader: a team skill's case never builds on it
        if kinds().get(case.skill) != "internal":
            raise CaseError(f"{case.id}: internal_world is only for a case of an internal skill")
        internal.resolve(case)
    # A written world never holds git metadata, whose hooks would run when the history is built, nor a symlink
    # that leads out of it, which would point the arm back at the source or the machine.
    problems = structure(case.world)
    if problems:
        raise CaseError(f"{case.id}: the world is unsound: {problems}")
    installs = plan(case, adapter, with_skill, skills_root, skill_dir, borrowed)
    _write(out, case, installs)
    return Arm(out, "borrowed_skill" if borrowed else "with_skill" if with_skill else "without_skill", installs)


def _empty(out):
    out = Path(out).resolve()
    if out.exists() and any(out.iterdir()):
        raise CaseError(f"{out} is not empty")
    return out


def _write(folder, case, installs):
    """Write an arm in `folder`: the world as written, its declared history, the installs, the files it edits in
    place (`edits`), exactly as `expected` does, and the setup commit."""
    shutil.copytree(case.world, folder, symlinks=True, dirs_exist_ok=True)
    pull = case.thread_data["pull_request"] if case.thread_data else None
    if case.commits:
        _history(folder, case.commits[:-1] if pull else case.commits, pull["base"] if pull else "main")
    for install in installs:
        for target in install.targets:
            # Only the files the install lists, with their executable bit, so nothing else in the source comes in.
            for rel, entry in install.files.items():
                if manifest.kind(entry) == "dir":
                    (folder / target / rel).mkdir(parents=True, exist_ok=True)
                else:
                    (folder / target / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(install.source / rel, folder / target / rel)
    edited = edits(case, installs)
    for path, text in edited.items():
        (folder / path).write_bytes(text)
    if case.commits:
        added = [target for install in installs for target in install.targets]
        added += [case.index["file"]] if case.index else []
        added += [path for path in edited if path != (case.index or {}).get("file")]
        if added:
            _git(folder, "add", "--force", "--", *added)
        _git(folder, "commit", "-q", "--allow-empty", "-m", SETUP_MESSAGE)
        if pull:
            _pull_request(folder, case.thread_data, case.commits[-1], added)
        # The index is rebuilt from the head tree with no file times or flags, so it is the same bytes in every
        # copy and is compared like any other file. git refreshes the times on its first status in the arm.
        _git(folder, "read-tree", "HEAD")
    for path in [folder / p for p in manifest.manifest(folder)] + [folder]:
        os.utime(path, (ARM_TIME, ARM_TIME), follow_symlinks=False)


def _git(world, *args):
    """Run git on the repository of `world` only. CaseError when git fails."""
    # Built from an allow list, never inherited: GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE and the like would point
    # git at another repository.
    env = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL") if key in os.environ}
    env.update(GIT_ENV, HOME=os.devnull)
    try:
        return subprocess.run(["git", f"--git-dir={world / '.git'}", f"--work-tree={world}",
                               "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={os.devnull}", *args],
                              cwd=world, env=env, check=True, capture_output=True, text=True).stdout
    except subprocess.CalledProcessError as error:
        raise CaseError(f"git {args[0]} failed: {error.stderr.strip()}") from None


def _history(world, commits, branch="main"):
    """Start the repository of `world` on `branch` and build `commits` there (only for a case that declares any)."""
    # No templates: `.git` holds only what the case declares, with no sample hooks or descriptions for a run to read.
    _git(world, "init", "-q", "--template=", f"--initial-branch={branch}")
    for commit in commits:
        _commit(world, commit)


def _commit(world, commit):  # one declared commit
    for path in commit["paths"]:
        if not (world / path).exists():
            raise CaseError(f"commit {commit['message']!r} names {path}, which is not in the world")
    _git(world, "add", "--force", "--", *commit["paths"])  # forced: a world .gitignore cannot drop a declared path
    _git(world, "commit", "-q", "--allow-empty", "-m", commit["message"])


def _pull_request(world, thread, last, setup):
    """The head branch, checked out, holding the case's `last` commit, which may not touch a path the base's setup
    commit added (`setup`), and an `origin` remote with both branches, as a clone that pushed it has them."""
    pull, repository = thread["pull_request"], thread["repository"]
    shared = sorted({p for p in last["paths"] for s in setup if _overlaps(p, s)})
    if shared:
        raise CaseError(f"the pull request's commit names {shared}, which the harness sets up on its base branch")
    _git(world, "checkout", "-q", "-b", pull["head"])
    _commit(world, last)
    _git(world, "remote", "add", "origin", f"https://github.com/{repository['owner']}/{repository['name']}.git")
    for branch in (pull["base"], pull["head"]):
        _git(world, "update-ref", f"refs/remotes/origin/{branch}", f"refs/heads/{branch}")
    _git(world, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{pull['base']}")  # as a clone
    _git(world, "branch", "-q", f"--set-upstream-to=origin/{pull['head']}")


def _replay(case, installs, near):
    """The `.git` entries an arm with `installs` must have, from the arm written again in a scratch folder, and its
    head commit (None without history). The scratch folder sits in `near`, on the arm's own filesystem, so git
    records the same `core.*` settings there as in the arm."""
    if not case.commits:
        return {}, None
    with tempfile.TemporaryDirectory(dir=near) as scratch:
        scratch = Path(scratch)
        _write(scratch, case, installs)
        entries = {p: e for p, e in manifest.manifest(scratch).items() if p.split("/")[0] == ".git"}
        return entries, _git(scratch, "rev-parse", "HEAD").strip()


def prove(case, adapter, base, with_arm, skills_root=None, skill_dir=None, borrowed_arm=None, borrowed=None):
    """Raise CaseError unless every arm built is exactly what the case says. Return the proof record. A skill with no
    folder yet has no with-skill arm (`with_arm` None). A borrowed arm (`borrowed_arm`, built from `borrowed`) is
    proved like every other, from the case and its plan.

    Each arm is read from disk again. Its manifest must equal the one rebuilt from the written world and the plan,
    entry for entry, the index file included. Its `.git` must equal the one written again from the case, entry for
    entry: none of any kind without commits. git never runs on an arm to prove it.
    """
    read, heads = {}, {}
    built = [(base, False, None), (with_arm, True, None), (borrowed_arm, False, borrowed)]
    for arm, with_skill, mapped in [one for one in built if one[0] is not None]:
        files, git = arm.read()
        installs = plan(case, adapter, with_skill, skills_root, skill_dir, mapped)
        want, _ = expected(case, installs)
        missing = sorted(set(want) - set(files))
        extra = sorted(set(files) - set(want))
        differ = sorted(p for p in want if p in files and files[p] != want[p])
        if missing or extra or differ:
            raise CaseError(f"the {arm.arm} arm is not what the case says: missing {missing}, extra {extra}, "
                            f"different {differ}")
        want_git, heads[arm.arm] = _replay(case, installs, arm.path.parent)
        if git != want_git:
            raise CaseError(f"the {arm.arm} arm's git history is not what the case declares")
        read[arm.arm] = want
    added = read.get("with_skill", read["without_skill"])
    return {"without_skill": manifest.digest(read["without_skill"]),
            "with_skill": manifest.digest(added) if with_arm else None,
            **({"borrowed_skill": manifest.digest(read["borrowed_skill"])} if borrowed_arm else {}),
            "git_heads": heads, "added": sorted(set(added) - set(read["without_skill"]))}
