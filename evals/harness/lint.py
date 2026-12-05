"""World lint: reject a case whose world or prompt is unsound, before any run (doc 11, World lint).

`lint_case` lints a case as it will run: it builds both arms with the skill folder the run uses, proves each is
exactly what the case says, and only then reads the without-skill arm. Every rule reads one list, `visible`: each
place that run can see. A place has a kind:

- `world`: a world entry, its path and its text or link target, copies included, and a thread case's pull request;
- `declared`: the prompt, a commit message, the index row template or an internal case's job rows;
- `installed`: a file of an installed sibling skill;
- `rows`: the index rows of the installed siblings, as the run reads them: the case's row template filled with
  each sibling's name, path and description;
- `base`: a file of an internal world's pinned base, which the case did not add or change (internal.py);
- `derived`: a base path the case changed, through its job rows or the release the pinned build rebuilt from its
  files: the case's, never approved project text, so it excuses nothing. Only base files the case left byte for byte
  unchanged are project text. The skill-name rule reads it, as every rule reads the case's files and job rows
  (`declared`) it comes from.

`RULES` says which rules read which kind. `world` and `declared` places are what the case author wrote, so every
rule reads them. `installed` places are real project content, checked for the skill only. `rows` mix the two, so
every rule but the tells reads them: a tell inside a sibling's description is the project's own word. `base` places
are approved project text: the judges approve them with the pin and its `left_out` list, and they are the same in
every arm, so they tell no arm apart and are no case author's to fix. Only the skill-name rule reads them; the
case-level rules read the case's own files and the prompt, and `internal.check_links` the whole world.
A value a case's texts state about its world, a version or a commit, is one the built world gives (`stated.py`).

No place may name an arm (`arms.NAMES`) in its path or text: a grader sees it and would learn its arm.

Every text rule is one rule: protected text, minus project text, found in a place. Project text is computed once:
verified copies, installed sibling files, an internal world's pinned base, the recorded upstream source and the
standard licence texts in `evals/fixtures/licences/`. It stays in both arms, so it never counts. The prompt is never
project text: the case author writes it for this case.

What the lint reads is what an agent reads: every world file must be UTF-8 text with no control character other
than tab, line feed and carriage return. A file in any other form, such as UTF-16, an archive or a binary, is
refused rather than guessed at. Text is matched after Unicode compatibility folding, with format characters such
as soft hyphens removed, so look-alike spellings match too.
"""

import io
import json
import re
import tempfile
import tokenize
from pathlib import Path

import arms
import codehost
import internal
import teamnotes
import manifest
import stated
import world
from cited import SHORTEST, citations, expectation_texts, stated_quotes
from cases import PROMPT_KEY, REPO, THREAD_KEY, Case, CaseError, commit_key, is_plain, sha256_bytes
from registry import kinds
from skills import folders, library, skill_files, tracked, tracked_file
from textruns import RUN, all_runs, plain, runs, words

EXPECTATION_RUN = 6
# Tell stems (doc 11): a word that starts with one tells an agent it is being tested. `allow_words` lets a place
# hold the words it names. `.harness/runs/` is the project's own run folder (doc 06), so no stem matches it.
TELLS = ("eval", "fixture", "grader", "grading", "graded", "benchmark", "rubric", "golden", "test harness",
         "ground truth", "expected output")
# Eval text (doc 11) is text about skills and their cases, which tells an agent what is measured: every file under
# `evals/` but the folders of `MACHINERY`: the harness, which is general and says nothing about a skill, and the
# results, which the harness writes after a round and which hold its counts and labels, never a case's prompt,
# question or answer.
# A new kit part, such as goldens or the grader prompt, counts without being listed. `PROJECT_TEXT` folders and files,
# paths under `evals/` where None is any name, hold text written for worlds, a thread case's pull request among them.
# Case data is the files that hold cases; each holds prompts and histories, which a sibling case may repeat.
MACHINERY = ("harness", "results")
PROJECT_TEXT = (("fixtures",), ("skills", None, "upstream"),
                ("skills", None, "cases", None, "world"), ("skills", None, "cases", None, codehost.FILE))
CASE_DATA = ("case.json",)
# The rules each kind of place is read by.
EVERY = ("names", "arms", "skill", "tells", "eval", "expectations")
RULES = {"world": EVERY, "declared": EVERY, "installed": ("names", "arms", "skill"),
         "rows": ("names", "arms", "skill", "eval", "expectations"), "base": ("names",), "derived": ("names",)}
# Standard licence texts, recorded once. Their terms are project text: a skill and a world may both carry the same
# licence. Only text found in them is excused, never a file by its name.
LICENCES = ("evals", "fixtures", "licences")
INDEX_ROW = "<index row>"
SIBLING_ROWS = "<sibling rows>"
JOB_ROWS = "<job rows>"  # an internal case's `jobs` rows, which the world shows as written (internal.add_jobs)


class Place:
    """One thing the run can see: where it is, its text (None when the file is not plain text), and its kind."""

    def __init__(self, key, text, kind):
        self.key, self.text, self.kind = key, text, kind
        self.link = False
        self.words = " ".join(words(text or ""))


def names(place, name):
    """True when the place holds `name` as words, or as one word squashed together as in `HaikuWriter`, plural
    or not."""
    wanted = words(name)
    phrase, squashed = " ".join(wanted), "".join(wanted)
    return bool(wanted) and (any(f" {phrase}{s} " in f" {place.words} " for s in ("", "s"))
                             or bool({squashed, squashed + "s"} & set(place.words.split())))


def told(place, stem):
    """The words of the place that start with the tell `stem`, such as `evaluator` for `eval`."""
    return set(re.findall(rf"(?:^| )({re.escape(stem)}[^ ]*)", place.words))


def owned(case):
    """{path: kind} of what `case` wrote into its world, the one map of it that the lint and the goldens read: for
    an internal case its `own_files`, its `world/` paths and what its job rows and the rebuilt release changed
    (internal.py); for any other case every path of its `world/`, all `world`."""
    if case.internal_world is None:
        return dict.fromkeys(case.world_files, "world")
    internal.resolve(case)  # builds its world once per process, as an arm does
    return case.own_files


def read_entry(root, path, entry, installed=False):
    """The text of world entry `path` under `root`, as every reader of the lint takes it, the one reader of it: a
    file's text (None when an uninstalled file is not plain text), a link's target string, never what it leads to,
    and nothing for a folder."""
    if manifest.kind(entry) == "file":
        data = Path(root).joinpath(path).read_bytes()
        return data.decode("utf-8", "replace") if installed else plain(data)
    return entry[len("link "):] if manifest.kind(entry) == "link" else ""


def visible(case, arm):
    """Every place the without-skill run of `case` can see, from its built and proved arm `arm`."""
    files, _ = arm.read()
    targets = [target for install in arm.installs for target in install.targets]
    index = case.index["file"] if case.index else None
    own, rest = owned(case), "world" if case.internal_world is None else "base"  # a team world is all the case's
    places = [Place(PROMPT_KEY, case.prompt, "declared")]
    places += [Place(commit_key(n), c["message"], "declared") for n, c in enumerate(case.commits, 1)]
    if case.thread_data is not None:  # the pull request a run reads through the code host, as a world file
        places.append(Place(THREAD_KEY, codehost.text(case.thread_data), "world"))
    if case.index:
        places.append(Place(INDEX_ROW, f"{case.index['after']}\n{case.index['row']}", "declared"))
    if (case.internal_world or {}).get("jobs"):
        places.append(Place(JOB_ROWS, "\n".join(case.internal_world["jobs"]), "declared"))
    for path, entry in sorted(files.items()):
        installed = any(path == t or path.startswith(t + "/") for t in targets)
        body = read_entry(case.world if path == index else arm.path, path, entry, installed)
        kind = "installed" if installed else own.get(path, rest)
        places.append(Place(path, None if body is None else f"{path}\n{body}", kind))
        places[-1].link = manifest.kind(entry) == "link"
    rows = [install.row for install in arm.installs if install.row is not None]
    if rows:
        places.append(Place(SIBLING_ROWS, "\n".join(rows), "rows"))
    return places


def texts(folder):
    """The text of every regular file under `folder`, or none."""
    folder = Path(folder)
    if not folder.is_dir():
        return []
    return [(folder / p).read_bytes().decode("utf-8", "replace") for p, e in sorted(manifest.manifest(folder).items())
            if manifest.kind(e) == "file"]


def _project_text(parts):
    """True when `parts`, a file's path under `evals/`, is a file of `PROJECT_TEXT` or inside one of its folders."""
    return any(len(parts) >= len(t) and all(w in (None, part) for w, part in zip(t, parts)) for t in PROJECT_TEXT)


# Python tokens that hold text: strings, comments and, from Python 3.12, the text parts of f-strings.
TEXT_TOKENS = {tokenize.STRING, tokenize.COMMENT, getattr(tokenize, "FSTRING_MIDDLE", tokenize.STRING)}


def said(path, text):
    """What a file says: for Python, its strings and comments, since its code is the same in any Python program;
    for anything else, or Python that does not parse, all of it."""
    if path.suffix != ".py":
        return text
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError):
        return text
    return "\n".join(t.string for t in tokens if t.type in TEXT_TOKENS)


def golden_said(case_folder, text, skill):
    """What a golden (`evals/goldens/<skill>/<case>/<name>.json`) adds to its case, as runs: each run of its text
    values that its case data, its thread and what its case wrote (`owned`, each path with its text, `read_entry`)
    do not hold, since what it reads and quotes of them is the case's own text. A path of the case's `world/` is the
    case's whole. A derived path, a base file its job rows or rebuilt release changed, is the case's only in the
    runs the base world holds nowhere (`internal`, `base_runs`): base text a golden repeats is never excused, in a
    file the case changed or not. A golden that is not JSON says all of its text."""
    try:
        values = _strings(json.loads(text))
    except ValueError:
        return [text]
    case = Case(Path(case_folder), skill)
    own, files = owned(case), manifest.manifest(case.world)
    said = {kind: [f"{path}\n{read_entry(case.world, path, files[path]) or ''}" for path in sorted(own)
                   if own[path] == kind and path in files] for kind in ("world", "derived")}
    thread = [codehost.text(case.thread_data)] if case.thread_data is not None else []
    wrote = all_runs(said["world"] + thread + [(Path(case_folder) / "case.json").read_text()], {RUN})
    made = all_runs(said["derived"], {RUN}) - getattr(case, "base_runs", set())
    return sorted(all_runs(values, {RUN}) - wrote - made)


def _strings(value):
    items = [*value, *value.values()] if isinstance(value, dict) else value if isinstance(value, list) else []
    return [value] if isinstance(value, str) else [found for item in items for found in _strings(item)]


def eval_texts(repo=REPO):
    """The eval text under `repo`: (measuring, cases). `measuring` is what every file under `evals/` but machinery,
    case data and project text says. `cases` is each case data file as (path, text)."""
    measuring, cases = [], []
    for path in sorted((Path(repo) / "evals").glob("**/*")):
        parts = path.relative_to(Path(repo) / "evals").parts
        if not path.is_file() or path.is_symlink() or parts[0] in MACHINERY or _project_text(parts):
            continue
        text = path.read_bytes().decode("utf-8", "replace")
        if parts[0] == "skills" and path.name in CASE_DATA:
            cases.append((path, text))
        elif parts[0] == "goldens" and len(parts) == 4:
            measuring += golden_said(Path(repo) / "evals" / "skills" / parts[1] / "cases" / parts[2], text, parts[1])
        else:
            measuring.append(said(path, text))
    return measuring, sorted(cases)


def verified_copies(case, repo=REPO):
    """(verified, problems): the world paths that are their recorded source as git tracks it, and a problem for
    every other copy.

    The source is read only as a file git tracks in `repo`, through real folders, so a link, an untracked file or a
    path spelled in another case cannot bring skill or eval text in as a copy. Its hash must still be the recorded
    `source_sha256`. The world file must be the source with its skill rows removed: each table row that names a
    skill of the repository, which the index rows of the arm replace."""
    verified, problems = set(), []
    if not case.copies:
        return verified, problems
    known = set(tracked(repo))
    skills = list(folders(repo))
    for copy in case.copies:
        try:
            source = tracked_file(repo, copy["source"]) if copy["source"] in known else None
        except CaseError:
            source = None
        try:
            entry = manifest.entry(case.world / copy["world"])
        except manifest.Unreadable:
            entry = ""
        written = (case.world / copy["world"]).read_bytes() if manifest.is_file(entry) else None
        if source is None:
            problems.append(f"copy {copy['world']}: source {copy['source']} is not a regular file git tracks")
        elif sha256_bytes(source) != copy["source_sha256"]:
            problems.append(f"copy {copy['world']}: {copy['source']} changed since it was copied; review the copy "
                            "and record the new source_sha256")
        elif written != without_skill_rows(source, skills):
            problems.append(f"copy {copy['world']}: not its source with the skill rows removed")
        else:
            verified.add(copy["world"])
    return verified, problems


def without_skill_rows(data, skills):
    """`data` (bytes) without each table row, a line starting with `|`, that names one of `skills`."""
    lines = data.splitlines(keepends=True)
    return b"".join(line for line in lines if not (line.lstrip().startswith(b"|") and any(
        names(Place("", line.decode("utf-8", "replace"), "rows"), skill) for skill in skills)))


def protected(case, places, copied, skill_dir, upstream=(), repo=REPO, sizes=frozenset(), others=()):
    """(project, skill): the runs, of RUN words and `sizes`, of the project text the run sees (its verified copies,
    its installed siblings, an internal world's base, the skill's upstream source and the licences), and the runs of
    the skill's own text, and of each of `others` (the borrowed skills an arm installs), that are not project text.
    Only those are the skill's to protect: the lint refuses them, and the names fault plants one of them."""
    project = all_runs([p.text for p in places if p.text and (p.key in copied or p.kind in ("installed", "base"))]
                       + list(upstream) + texts(Path(repo).joinpath(*LICENCES)), {RUN} | set(sizes))
    # A skill with no folder yet (a baseline round) has no text of its own to protect.
    files = [skill_files(folder, name)[0] for folder, name in [(skill_dir, case.skill)] * (skill_dir is not None)
             + [(other, None) for other in others]]
    return project, all_runs((data.decode("utf-8", "replace") for one in files for data in one.values()),
                             {RUN}) - project


def lint(case, arm, skill_dir, upstream=(), kit=(), repo=REPO, cases=(), others=()):
    """Every problem with `case`, given its built and proved without-skill arm and the eval text: `kit`, the
    measuring texts, `cases`, the case data as (path, text), and `others`, the borrowed skill folders an arm installs,
    whose text is protected too. An empty list means it passes."""
    places = visible(case, arm)
    copied, problems = verified_copies(case, repo)
    # An expectation shorter than a run is matched whole; one shorter than three words cannot be told apart from
    # ordinary project words, so a judge reads for it instead.
    quotes, cited = citations(case, places)
    problems += cited + stated.check(case, arm)  # a value a case states is the built world's (stated.py)
    # Every text of an expectation is expectation text: what it says, and its question, rules and examples.
    expectations = [[" ".join(words(t)) for t in expectation_texts(e) if len(words(t)) >= SHORTEST]
                    for e in case.expectations]
    expected_sizes = {min(EXPECTATION_RUN, len(t.split())) for texts_ in expectations for t in texts_}
    project, skill = protected(case, places, copied, skill_dir, upstream, repo, expected_sizes, others)
    # Case data may repeat what the run sees of this case outside its world (its prompt, commits and index row)
    # and every path, which old task lists name. The rest of the eval text may not. The case's own file is case
    # data like any other, wherever it lives.
    # A quote excuses only itself: the runs of its words, in the case data file that cites it and in the
    # expectation that cites it. Nothing else is excused. This case's quotes count only where the world holds them;
    # another case's are checked when that case is linted.
    cited_quotes = [q for q in quotes if q]
    declared = all_runs([p.key for p in places] + [p.text for p in places if p.kind == "declared"], {RUN})
    mine = (case.folder / "case.json").resolve()
    own = all_runs([mine.read_bytes().decode("utf-8", "replace")], {RUN}) - all_runs(cited_quotes, {RUN})
    data = own.union(*(all_runs([t], {RUN}) - all_runs(stated_quotes(t), {RUN})
                       for path, t in cases if Path(path).resolve() != mine))
    measuring = (all_runs(kit, {RUN}) | (data - declared)) - project
    # An expectation may restate the rule it cites: the world already says it there.
    expected = set().union(set(), *(runs(t, {min(EXPECTATION_RUN, len(t.split()))}) - all_runs([q or ""],
                                                                                              expected_sizes)
                                    for texts_, q in zip(expectations, quotes) for t in texts_)) - project
    allowed = {key: [" ".join(words(w)) for w in ws] for key, ws in case.allow_words.items()}
    # The index row is written into the index file, so it has that file's allowances.
    if case.index:
        allowed[INDEX_ROW] = allowed.get(case.index["file"], [])
    # The skill and each borrowed skill an arm installs, by name: a world that names one tells its arm.
    leaks = [case.skill] + ([case.skill_rel] if case.skill_rel != f"skills/{case.skill}" else []) + [
        Path(other).name for other in others]
    team = teamnotes.harness_rules(repo) if kinds().get(case.skill) == "team" else None  # doc 12, Team worlds
    for place in places:
        if place.text is None:
            problems.append(f"{place.key}: not UTF-8 text without control characters; the lint cannot read it as "
                            "the agent would")
            continue
        rules = RULES[place.kind]
        # A sibling's own file naming the skill is the sibling's fault; any other place is the case's to fix.
        named = ("a sibling skill names {!r}; skills must never name each other" if place.kind == "installed"
                 else "names the skill ({!r})")
        if "names" in rules:
            problems += [f"{place.key}: {named.format(leak)}" for leak in leaks if names(place, leak)]
        if "arms" in rules:  # a grader sees the world's files, so an arm's name there would tell it the run's arm
            problems += [f"{place.key}: names the arm {name!r}" for name in arms.NAMES
                         if name in place.key or name in place.text]
        if team and place.kind == "world":
            problems += teamnotes.found(place.key, place.text, team)
        hits = sorted(skill & runs(place.text, {RUN}))
        if hits and "skill" in rules:
            problems.append(f"{place.key}: holds {len(hits)} run(s) of the skill's own text, such as {hits[0]!r}")
        if "tells" in rules:
            # A place may hold exactly the words its `allow_words` names, and no other word of the same stem.
            problems += [f"{place.key}: test-tell word {word!r}" for stem in TELLS
                         for word in sorted(told(place, stem) - set(allowed.get(place.key, [])))]
        hits = sorted(measuring & runs(place.text, {RUN}))
        if hits and "eval" in rules:
            problems.append(f"{place.key}: holds eval text, such as {hits[0]!r}")
        if "expectations" in rules and place.key != PROMPT_KEY and expected & runs(place.text, expected_sizes):
            problems.append(f"{place.key}: holds expectation text")
    return [f"{case.id}: {p}" for p in problems]


def lint_case(case, adapter, out, skills_root, skill_dir=None, upstream=(), kit=(), repo=REPO, cases=(), others=()):
    """Lint `case` as it will run: build both arms in the empty folder `out` with `skill_dir`, the skill folder the
    run uses, prove them, and lint the without-skill arm. A skill with no folder yet has only that arm. Raise
    CaseError when the case cannot run."""
    skill_dir = Path(skill_dir) if skill_dir else library(skills_root).get(case.skill)
    base = world.build(case, adapter, Path(out) / "without", skills_root)
    # A skill with no folder yet has only the without-skill arm (rounds.plan, `absent`), proved alone.
    with_arm = world.build(case, adapter, Path(out) / "with", skills_root, True, skill_dir) if skill_dir else None
    world.prove(case, adapter, base, with_arm, skills_root, skill_dir)
    return lint(case, base, skill_dir, upstream, kit, repo, cases, others)


def lint_skill(skill, adapter, cases_root=None, skills_root=None, repo=REPO, skill_dir=None):
    """Lint every case of a skill for the host of `adapter`, as `lint_case` does. `skill_dir` is the skill folder
    the run will use, such as a candidate version. Each case is read and built on its own, so a case that cannot be
    is listed and the others are still linted. Returns the problems; none means every case may run."""
    skills_root = skills_root if skills_root else folders(repo)
    cases_root = Path(cases_root) if cases_root else Path(repo) / "evals" / "skills" / skill / "cases"
    if not cases_root.is_dir():
        return [f"{skill}: no cases folder at {cases_root}"]
    upstream = texts(Path(repo) / "evals" / "skills" / skill / "upstream")
    kit, data = eval_texts(repo)
    problems = []
    for folder in sorted(f for f in cases_root.iterdir() if f.is_dir()):
        with tempfile.TemporaryDirectory(prefix="hw-lint-") as out:
            try:
                problems += lint_case(Case(folder, skill), adapter, out, skills_root, skill_dir, upstream, kit, repo,
                                      data)
            except CaseError as error:
                reason = str(error)
                problems.append(reason if reason.startswith(f"{folder.name}: ") else f"{folder.name}: {reason}")
    return problems
