"""The runs of a round (doc 11, Rounds, results and labels): one run of one case, in one arm, on one host, keyed
by the hashes of its inputs, stored once, and remade only when it is missing or void.

One rule: a run is named by its key, the hash of everything that decides it: the case, every skill an arm
installs, the adapter, the host's version and model from the round's manifest, the arm, the run's number, the run's
own settings (`drift`, which decides what evidence counts as the agent's, and the time budget), and the runner code
that affects a run (`RUNNER`). The jail's settings are not in the key: the jail is audited on every run, and one
that fails its audit stops the round. A run whose key holds a bundle is kept, so a resumed round remakes only
missing or voided runs, and a changed input gives a new key, never a changed run.

- The arms a case runs in, what each installs, and which pin a load are the arm table's (`arms.py`): no run tests an
  arm by its name.
- `key(record, skill, case_id, arm, host, number, drift, timeout, lead)`: the run's key, from the manifest `record`,
  with the manifest's `pinned` flag and a pinned run's lead line. Its number is 1 to the plan's `runs`, plus its
  `extra_runs` (`extra`) for the extra runs of a split case.
- `run(record, store, case, arm, host, number, adapter, drift, version, ...)`: the run with that key in
  `<store>/<round>/runs/<key>/`. A run that holds `bundle/` is kept. Otherwise both arms are built and proved, the
  arm is run in its jail through `host.run`, and its evidence (`evidence.collect`) is stored. A run is void, with
  `void.json` holding why, only for a harness fault: the host failed, its version is not the manifest's, a run of
  a thread case made a `gh` call the stand-in reported it does not answer (`ghcalls.limit`), or the evidence of a
  run in an arm the backstop reads (`arms.Arm.backstop`) holds a long passage of the skill's own text
  (`backstop.check`). The bundle of either is kept under `voids/<n>/` for a judge and never scored; shorter
  backstop matches go to `backstop.json` beside the bundle. What the agent did, a run that timed out included, is
  never a void. A voided slot gets one remake; voided again, it stays empty. `void.json` keeps every void of the
  slot, a remade one too, for the void rate. A jail that fails its audit or a canary in the output raises: the
  round stops. A run is made only from the repository at the round's commit, so it builds exactly the inputs the
  manifest hashed.
- A pinned run (`arms.pinned`, doc 12, Proven use) whose evidence proves no load (`evidence.loaded`) is `not loaded`,
  never a void: its bundle is kept under `not-loaded/<n>/` and `not-loaded.json` holds why. It is tried once more at
  once, unless the slot was already remade; not loaded again, the slot stays unscored and is not run again. A slot
  marked `unsettled.json` (doc 12, Remakes: its own page's answer was not settled) has its first try moved aside to
  `unsettled/0/` (`_set_aside`) and is run again; that remake, a void's and a not-loaded try's share one count
  (`TRIES`), so a slot is remade once whichever comes first. `tries` lists every try kept aside, for each count of
  tries. A pinned run's prompt starts with its lead line (`lead`: the adapter's `pin` of the skill at its declared path,
  through `host.lead`), never written in the case; every other run's prompt is the case's own. The grader page keeps the
  case's prompt as its request.
- An arm that installs the borrowed skills (`arms.MAPPED`) installs the folders the manifest's `borrowed` entry
  names, each hashed again first (`borrowed.problems`), so a changed folder stops the round. Its lead line and its
  load proof name the entry's `pin`, where the host discovers it (`world.discovery`). Every run of a case with that
  arm records the borrowed installs in its overlay, so every arm's view hides the same.

Standard library only.
"""

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import contextlib

import arms
import backstop
import borrowed
import codehost
import contain
import evidence
import ghcalls
import host
import kit
import manifest
import rounds
import skills
import sources
import world
from cases import REPO

HARNESS = Path(__file__).resolve().parent
# The runner code that affects a run: its jail and gate, the host contract, the world builder and the evidence.
RUNNER = ("arms.py", "audit.py", "backstop.py", "borrowed.py", "cases.py", "codehost.py", "contain.py", "evidence.py",
          "gate.py", "ghanswers.py", "ghcalls.py", "ghcli.py", "ghstand.py", "host.py", "lint.py", "manifest.py",
          "powers.py", "registry.py", "runs.py", "scrub.py", "skills.py", "textruns.py", "world.py")
BUNDLE, VOID, VOIDS, SHORT = "bundle", "void.json", "voids", "backstop.json"
UNSETTLED, UNSETTLED_RUNS = "unsettled.json", "unsettled"  # a slot owed a remake for its own page (doc 12, Remakes)
KEPT_GRADES = "kept-grades"  # each run's grade, kept across attempts: `<store>/<round>/kept-grades/<key>.json`
UNLOADED, UNLOADED_RUNS = "not-loaded.json", "not-loaded"
TIMEOUT = 900  # seconds a run may take, unless the caller names another
TRIES = 2  # a slot gets at most one remake, for a void, a try not loaded or an unsettled page alike (doc 12, Remakes)


class RunError(RuntimeError):
    """A run that cannot be named or stored, with the reason. The round stops."""


def runner(folder=HARNESS):
    """The hash of the runner code that affects a run."""
    return manifest.digest({name: manifest.entry(Path(folder) / name) for name in RUNNER})


def lead(record, case, arm, adapter):
    """The lead line of a pinned run (`pinned`): the load of the skill it pins at its `SKILL.md`; None for any
    other."""
    return host.lead(adapter, *pin(record, case, arm, adapter)) if arms.pinned(record, case, arm) else None


def pin(record, case, arm, adapter):
    """(name, `SKILL.md` path) of the skill a run of `arm` pins: the skill at its declared folder, or for the
    borrowed arm the entry's `pin` where the host discovers it."""
    if arms.ours(arm) == arms.MAPPED:
        name = record["borrowed"][case.skill]["pin"]
        return name, f"{world.discovery(case, adapter, name)}/SKILL.md"
    return case.skill, f"{case.skill_rel}/SKILL.md"


def mapped(record, case, repo):
    """{name: folder} of the borrowed folders the manifest maps `case`'s skill to when the case runs in an arm that
    installs them, each hashed again and held to its README row first (`borrowed.problems`); None otherwise."""
    entry = record.get("borrowed", {}).get(case.skill)
    if entry is None or arms.MAPPED not in map(arms.ours, arms.of(record, case)):
        return None
    wrong = borrowed.problems(repo, {case.skill: entry})
    if wrong:
        raise RunError("; ".join(wrong))
    return {name: Path(repo) / one["path"] for name, one in entry["folders"].items()}


def extra(record):
    """The extra runs the plan of round `record` allows per split case and arm (`extras.wanted`): 0, 3 or 6, and 0
    for a manifest written before plans named them. A run numbered above `runs` is one of them."""
    return record["plan"].get("extra_runs", 0)


def key(record, skill, case_id, arm, host_name, number, drift, timeout=TIMEOUT, code=None, lead=None):
    """The key of one run, from the round's manifest `record` and the run's own settings: `drift`, the host's tools
    and drift record, `timeout`, its time budget in seconds (a run that timed out is scored), and `lead`, a pinned
    run's lead line (`lead`). `code` is the runner's hash (`runner`)."""
    if (arm not in arms.allowed(record, skill, case_id) or skill not in record["cases"]
            or case_id not in record["cases"][skill]):
        raise RunError(f"{skill}/{case_id}, {arm}: not a run of round {record['round']}")
    if host_name not in record["hosts"] or not 1 <= number <= record["plan"]["runs"] + extra(record):
        raise RunError(f"{host_name}, run {number}: not a run of round {record['round']}")
    inputs = {"skill": skill, "case_id": case_id, "case": record["cases"][skill][case_id], "skills": record["skills"],
              "arm": arm, "number": number, "drift": drift, "timeout": timeout,
              "adapter": record["adapters"][host_name], "host": record["hosts"][host_name],
              "runner": code or runner(), "pinned": record.get("pinned") is True}
    if lead is not None:
        inputs["lead"] = lead
    if record.get("trial") is True:  # a trial's runs are its own: no round's key is ever one of them
        inputs["trial"] = True
    if arms.ours(arm) == arms.EARLIER:
        inputs["previous"] = record["previous"][skill]
    if arms.ours(arm) == arms.MAPPED:
        inputs["borrowed"] = record["borrowed"][skill]
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def folder(record, store, run_key, repo=REPO):
    """The folder of one run in the store, which the store check keeps outside the working tree."""
    runs = Path(store) / record["round"] / "runs"
    try:
        (kit.store_folder(store, repo) / record["round"] / "runs").mkdir(parents=True, exist_ok=True)
        return kit.store_folder(runs / run_key, repo)  # the slot itself, resolved, so a link at it is checked too
    except kit.KitError as error:
        raise RunError(str(error)) from None


def stored(path):
    """("kept", the bundle's folder) for a run whose bundle loads, ("void", [why, for each void]) for a voided one,
    or None."""
    path = Path(path)
    if (path / BUNDLE).is_dir() and not (path / BUNDLE).is_symlink():
        evidence.load(path / BUNDLE)  # every blob read back by its hash, or it raises
        return "kept", path / BUNDLE
    if (path / VOID).is_file() and not (path / VOID).is_symlink():
        return "void", json.loads((path / VOID).read_text())["reasons"]
    return None


def run(record, store, case, arm, host_name, number, adapter, drift, version, timeout=TIMEOUT, repo=REPO,
        **containment):
    """The run of `case` in `arm` on `host_name`, number `number`, in round `record`, from the repository `repo`
    at the round's commit. `version` is the host's version as its jail finds it now; `drift` its tools and drift
    record (`probes.drift`); `containment` passes on to `contain.Containment`. Return {"key", "status", and
    "bundle" or "reason"}: `kept` or `made` with its bundle, `void` with why, `empty` for a slot whose one remake
    is spent and ended void, or `not loaded` for a pinned slot whose one remake is spent and one of its tries was not
    loaded."""
    if sources.commit(repo) != record["commit"]:  # the inputs the run builds are the ones the manifest hashed
        raise RunError(f"{repo} is not at round {record['round']}'s commit {record['commit']}")
    line = lead(record, case, arm, adapter)
    run_key = key(record, case.skill, case.id, arm, host_name, number, drift, timeout, lead=line)
    path = folder(record, store, run_key, repo)
    _set_aside(path)  # a first try owed a remake for its own page goes aside before the slot is read
    found = stored(path)
    if found and found[0] == "kept":
        return {"key": run_key, "status": "kept", "bundle": str(found[1])}
    voids, unloaded = (found[1] if found else []), _reasons(path / UNLOADED)
    if len(voids) + unsettled(path) + len(unloaded) >= TRIES:  # one remake, whatever unscored the first try
        return {"key": run_key, "status": "not loaded" if unloaded else "empty",
                "reason": "; ".join(unloaded or voids)}
    planned = record["hosts"][host_name]
    if version != planned["version"]:
        return _void(path, run_key, voids, f"the host's version {version} is not the manifest's "
                                           f"{planned['version']}")
    if arm not in arms.of(record, case):
        raise RunError(f"{case.skill}/{case.id}: the round does not run it in {arm}")
    skills_root = skills.folders(repo)
    with contextlib.ExitStack() as stack:
        skill_dir = skills_root.get(case.skill)
        if arms.ours(arm) == arms.EARLIER:  # the previous version, read and hashed again through the one reader of it
            kept = record["previous"][case.skill]
            try:
                skill_dir, _ = stack.enter_context(sources.previous(repo, case.skill, kept["commit"], kept["sha256"]))
            except rounds.RoundError as error:
                raise RunError(str(error)) from None
        scratch = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="r-")))
        absent = case.skill in record.get("absent", [])  # no folder yet: no arm with it is built
        folders = mapped(record, case, repo)
        installs = arms.ours(arm)
        base = world.build(case, adapter, scratch / "a", skills_root)
        other = None if absent or installs == arms.MAPPED else world.build(case, adapter, scratch / "b",
                                                                            skills_root, True, skill_dir)
        side = world.build(case, adapter, scratch / "c", skills_root, borrowed=folders) \
            if installs == arms.MAPPED else None
        world.prove(case, adapter, base, other, skills_root, skill_dir, side, folders)  # each differs by its installs
        chosen = side if installs == arms.MAPPED else base if installs is None else other
        # The skill's own runs, read from the proved arm the run gets before the host can change it
        # (`backstop.protected`): what that arm installs, such as a borrowed skill, is text the run may show.
        own = backstop.protected(case, chosen, skill_dir, repo) if arms.BY_NAME[arm].backstop else None
        contained = contain.Containment(adapter, case.kind, chosen.path, manifest.manifest(chosen.path),
                                        root=scratch / "run", code_host=codehost.mount(case, scratch / "gh"),
                                        **containment)
        prompt = case.prompt if line is None else f"{line}\n\n{case.prompt}"
        result = host.run(contained, prompt, skills=[i.name for i in chosen.installs],
                          model=planned["model"], timeout=timeout)
        layer = evidence.overlay(case, adapter, skills_root, skill_dir, folders)
        # Collected first, failed or not, so a canary in any output stops the round (`scrub.Leak`).
        bundle, blobs = evidence.collect(contained, result, case, arm, layer, drift, version["version"],
                                         planned["model"])
        if bundle["failure"] and not result.timed_out:  # the host failed, not the agent: a harness fault
            return _void(path, run_key, voids, f"the host failed: {bundle['failure']}")  # scrubbed by `collect`
        called = ghcalls.limit(bundle["requests"], case.thread_data)  # the stand-in's limit: a harness fault
        if called:  # kept, as a fingerprint void's is, where no reader scores it
            _keep(path / VOIDS / str(len(voids)), bundle, blobs)
            return _void(path, run_key, voids, f"a gh call the stand-in code host does not answer: {called[:200]}")
        # A run that timed out is what the agent did in the time it had, and is scored like any other.
        # After `collect`, so a canary has stopped the round already.
        found = None if own is None else backstop.check(bundle, blobs.__getitem__, own)
        path.mkdir(exist_ok=True)
        if found and found["void"]:  # the run saw the skill: void, with its evidence kept where no reader scores it
            _keep(path / VOIDS / str(len(voids)), bundle, blobs)
            where, length, span = found["void"][0]
            return _void(path, run_key, voids, f"fingerprint hit: {length} words of the skill's own text in {where}: "
                                               f"{span[:200]}")
        name = pin(record, case, arm, adapter)[0]
        source = folders[name] if installs == arms.MAPPED else skill_dir
        text = (Path(source) / "SKILL.md").read_text(errors="replace") if source else ""
        paths = [path for one in evidence.installs_of(layer) if one["skill"] == name for path in one["paths"]]
        missed = arms.pinned(record, case, arm) and not evidence.loaded(bundle, name, paths, text)
        if missed:  # kept where no reader scores it, under its own marker: not a void, never a harness fault
            _keep(path / UNLOADED_RUNS / str(len(unloaded)), bundle, blobs)
            _mark(path / UNLOADED, [*unloaded, "the run's evidence proves no load of the skill"])
        else:
            made = path / f".{BUNDLE}.{os.getpid()}"
            shutil.rmtree(made, ignore_errors=True)
            evidence.store(bundle, blobs, made)  # written and read back beside its name, then moved into place
            if found is not None:
                (path / SHORT).write_text(json.dumps({"short": found["short"]}, indent=1) + "\n")
            os.rename(made, path / BUNDLE)
    if missed:  # tried once more; not loaded then too, the slot is `not loaded` and stays so
        return run(record, store, case, arm, host_name, number, adapter, drift, version, timeout, repo, **containment)
    return {"key": run_key, "status": "made", "bundle": str(stored(path)[1])}


def unsettled(path):
    """How many tries of the run slot at `path` were remade because their own page was not settled: 0 or 1."""
    return min(1, len(_reasons(Path(path) / UNSETTLED)))  # one remake, however many reasons the marker gives


def mark_unsettled(path, why):
    """Mark the slot at `path` owed a remake for its own page (`remakes.remakes_gate`), with `why`. A slot marked
    already keeps its marker, so its one remake is never asked twice."""
    if not unsettled(path):
        _mark(Path(path) / UNSETTLED, [why])


def remade(path):
    """[(kind, why)] of each try of the slot at `path` that no reader scores, when the slot was remade: it holds such
    a try and one more try besides. [] for a slot never remade. Read from the slot's records alone: each void's and
    each try not loaded's reason, and a first try set aside for its own page once its bundle is aside
    (`unsettled/0/`), never from the marker alone. The label lists these (doc 12, Remakes)."""
    path = Path(path)
    unscored = [("void", why) for why in _reasons(path / VOID)] + [
        ("not loaded", why) for why in _reasons(path / UNLOADED)] + [
        ("unsettled", why) for why in _reasons(path / UNSETTLED)[:1] if (path / UNSETTLED_RUNS / "0" / BUNDLE).is_dir()]
    return unscored if len(unscored) + (path / BUNDLE).is_dir() >= TRIES else []


def tries(path):
    """[(kind, bundle)] of each try of the slot at `path` kept aside where no reader scores it: a `void`'s that kept
    its evidence, a `not loaded` one's and an `unsettled` first try's, in order. The one list every count of a
    slot's tries reads: cost, code host tries and grader agreement."""
    path = Path(path)
    return [(kind, bundle) for kind, kept in (("void", VOIDS), ("not loaded", UNLOADED_RUNS),
                                               ("unsettled", UNSETTLED_RUNS))
            for bundle in sorted(path.glob(f"{kept}/*/{BUNDLE}"), key=lambda one: int(one.parent.name))]


def _set_aside(path):
    """Move a slot's first try aside to `unsettled/0/` once the slot is marked unsettled (`UNSETTLED`): its kept
    grade, its checks and backstop matches, and its bundle last, each by one rename skipped when already done, so a
    stop between two moves is finished on the next entry. Once the first try's bundle is aside, the slot's bundle is
    its remake's and is never moved."""
    aside = Path(path) / UNSETTLED_RUNS / "0"
    if not unsettled(path) or (aside / BUNDLE).exists():
        return
    aside.mkdir(parents=True, exist_ok=True)
    kept = Path(path).parent.parent / KEPT_GRADES / f"{Path(path).name}.json"
    for source, target in ((kept, aside / "grade.json"), (Path(path) / "checks.json", aside / "checks.json"),
                           (Path(path) / SHORT, aside / SHORT), (Path(path) / BUNDLE, aside / BUNDLE)):
        if source.exists() and not target.exists():
            os.rename(source, target)


def misses(path):
    """How many tries of the run slot at `path` (`folder`) were not loaded: the one count of them, which the run
    gate's stop and the pinned-load rate both read."""
    return len(_reasons(Path(path) / UNLOADED))


def _reasons(marker):
    """The reasons a slot's marker file keeps, one for each try it names, or none."""
    return json.loads(marker.read_text())["reasons"] if marker.is_file() and not marker.is_symlink() else []


def _mark(marker, reasons):
    fresh = marker.with_name(f".{marker.name}.{os.getpid()}")
    fresh.write_text(json.dumps({"reasons": reasons}, indent=1) + "\n")
    os.replace(fresh, marker)


def _keep(kept, bundle, blobs):
    """A bundle no reader scores, stored at `kept` in its slot: a void's or an unloaded try's evidence."""
    shutil.rmtree(kept, ignore_errors=True)
    kept.parent.mkdir(parents=True, exist_ok=True)
    evidence.store(bundle, blobs, kept / BUNDLE)


def _void(path, run_key, voids, reason):
    path.mkdir(exist_ok=True)
    _mark(path / VOID, [*voids, reason])
    return {"key": run_key, "status": "void", "reason": reason}
