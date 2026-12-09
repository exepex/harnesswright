"""Rounds (doc 11, Rounds, results and labels): the plan of a round and its manifest.

One rule: a round decides nothing a stored, hashed record cannot show. `round plan` reads a plan file, checks it
against one schema of what it may hold, and writes the round's manifest to the round store: the hash of every
world and case, every skill an arm installs with its upstream source, kit part and adapter, and each host's
version, as the host's own jail finds it. Every later gate of the round reads its inputs through this manifest.

Plan file fields (`PLAN`), each with the one shape it may take; anything else is refused with the reason:

- `round`: the round's name, a plain name. Its manifest is `<store>/<round>/manifest.json`.
- `skills`: `{skill: [case ids]}`, at least one skill and one case each. Every case is named: none is added by
  default.
- `hosts`: `[{"adapter": name, "model": text}]`, at least one, each adapter once. `model` is required: a host
  that does not report the model it used (Codex does not) must have one named here, and a host's default model
  changes over time, so every plan pins the model each host runs.
- `runs`: runs per case, per arm and per host, 1 to 20.
- `extra_runs` (optional): 0, 3 or 6, the extra runs a split case may get per arm when a measure is too close
  (`extras.wanted`); 0, or none named, turns them off. The manifest keeps it with the plan.
- `previous` (optional): `{skill: commit}`, for a skill of `skills`, the full commit of its previous version. Its
  task cases then run in a third arm, `previous_version`, with the skill as that commit holds it (`previous`).
- `fault_case` (optional): `{"skill", "case"}`, a case of a skill the repository holds, on which the fault gate
  plants its faults. Needed when no case of the plan is of a skill the repository holds and runs in both arms.
- `trial` (optional): `true` for a trial of new task cases (`trial.py`, doc 12, Trial), which `round trial` plans and
  runs: the without-skill arm only, graded with no goldens, for the graders' agreement per question. A trial plan
  is refused unless `trial.refused` finds nothing; it needs no fault case and is in no results file, so the
  versions it would compare are not read (`versions`). `round plan` refuses a trial plan; `round run` resumes one.

A skill of `skills` with cases but no folder yet is `absent` in the manifest: its first baseline round, which runs
its task cases in each arm that installs nothing of it, without it and beside a borrowed skill it is mapped to
(`arms.of`). It may have no trigger case and no previous version, and its
label is at most `incomplete`. The fault gate plants on a case of a skill the repository holds, since every fault
needs a skill's files, and that runs in both arms.

The manifest records, for each skill, the situations `evals/situations.json` says its cases must cover (`listed`,
null when the file does not list the skill) and the situation of each of its cases (doc 11, Pressure situations).
A `check-cannot-run` case runs with the skill only (`arms.of`), so a skill with no folder yet cannot run one.
It records the same of hand-offs (`handoffs`): the skills `evals/handoffs.json` lists the skill as taking files
from, and each hand-off case's source and soundness. A plan whose hand-off cases break the twin rule is refused
(`handoffs.problems`). A pair the file lists as taking a planned skill's output whose check cannot run refuses
the plan (`handoffs.unchecked`).

Every manifest records `pinned: true`: task runs of the with-skill and previous-version arms start with the lead
line that pins the skill's load (`arms.pinned`, doc 12, Proven use). A manifest without the flag, written before
pinning, is a round whose runs are not pinned, and it resumes as it was planned.

The manifest records, for each skill of the plan with a folder, the last version `evals/results/<skill>.json`
records as `verified` on the reference host (`versions.verified`, `results.verified`). A skill that changed since
then, and that the plan runs a task case of, must name that version as `previous`, so it is compared inside the
round on one setup (doc 12, One setup); the plan is refused otherwise, naming the version. An unchanged skill, or
one run in trigger cases only, has no previous arm, and its round makes no cross-round claim. A results entry
written before skill hashes were recorded is unknown, and the manifest says so. Results keep rounds in name order,
which picks that version, so a round's name must sort after every round in each planned skill's results file
(`versions.ordered`); planning the same round again is allowed.

The manifest records each planned skill's kind (`kinds`), as `evals/kinds.json`, a kit part, declares it
(`registry.kinds`, doc 12, Skill kinds); a plan cannot set one, and an undeclared kind is null. An internal skill runs
with the skill and its previous version only (`arms.of`), so it cannot be absent, and its cases are never the
fault gate's: a round whose skills are all internal names a team skill's `fault_case`. The manifest records the
list of harnesswright's own checks (`own_checks`, `evals/own-checks.json`, a kit part), which an internal label
reads.

The manifest records, for each team skill, each arm's release proof and run-time files by hash (`release_proof`,
`teamrelease.proofs`), before any case runs. A previous version that installs the same is refused (`installed`).

The manifest records, for each planned skill that `evals/borrowed.json`, a kit part, maps, its whole entry
(`borrowed`, `borrowed.planned`): the borrowed folders, their hashes and where they came from. A borrowed folder
that no longer hashes to its entry, or has no matching row in `borrowed/README.md`, refuses the plan.

A round's manifest is written once. Planning a round again gives the same manifest or is refused, so a round's
inputs never change under its name. A changed input is a new round.

Run from the repository root:

    python3 evals/harness/rounds.py plan PLAN.json --store DIR [--host-path PATH ...]
    python3 evals/harness/rounds.py run ROUND --store DIR [--host-path PATH ...] [--seed N]
    python3 evals/harness/rounds.py trial PLAN.json --store DIR [--host-path PATH ...] [--seed N]

`--host-path` names a host's install under the operator's home, which its jail refuses unless it is named.
`round run` takes a planned round through its gates (`gates.py`).

Standard library only.
"""

import argparse
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # its imports leave no bytecode in the kit's folder, which must hold only tracked files
import borrowed  # noqa: E402
import cases  # noqa: E402
import contain  # noqa: E402
import handoffs  # noqa: E402
import host  # noqa: E402
import kit  # noqa: E402
import manifest  # noqa: E402
import probes  # noqa: E402
import registry  # noqa: E402
import skills  # noqa: E402
import teamrelease  # noqa: E402
import trial  # noqa: E402
from cases import REPO, CaseError, is_name  # noqa: E402
from sources import COMMIT, RoundError, commit, previous, skill, tracked_digest  # noqa: E402

sys.modules.setdefault("rounds", sys.modules[__name__])  # run as a script, `gates` imports this copy, not another

ADAPTERS = REPO / "adapters"
MANIFEST = "manifest.json"
RUNS = range(1, 21)


def _host(value):
    return (isinstance(value, dict) and set(value) == {"adapter", "model"} and is_name(value["adapter"])
            and cases.is_text(value["model"]))


PLAN = {
    "round": is_name,
    "skills": lambda v: (isinstance(v, dict) and v and all(
        is_name(k) and isinstance(ids, list) and ids and all(is_name(i) for i in ids) and len(set(ids)) == len(ids)
        for k, ids in v.items())),
    "hosts": lambda v: (isinstance(v, list) and v and all(_host(h) for h in v)
                        and len({h["adapter"] for h in v}) == len(v)),
    "runs": lambda v: type(v) is int and v in RUNS,
    "extra_runs": lambda v: type(v) is int and v in (0, 3, 6),
    "previous": lambda v: (isinstance(v, dict) and v and all(
        is_name(k) and isinstance(c, str) and COMMIT.fullmatch(c) for k, c in v.items())),
    "fault_case": lambda v: isinstance(v, dict) and set(v) == {"skill", "case"} and all(map(is_name, v.values())),
    "trial": lambda v: v is True,
}
OPTIONAL = {"previous": {}, "fault_case": None, "extra_runs": 0, "trial": False}


def read_plan(path):
    """The plan file at `path`, checked against `PLAN`."""
    try:
        data = json.loads(Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RoundError(f"{path}: not a UTF-8 JSON plan: {error}") from None
    if not isinstance(data, dict):
        raise RoundError(f"{path}: a plan is one JSON object")
    unknown = sorted(set(data) - set(PLAN))
    missing = sorted(set(PLAN) - set(data) - set(OPTIONAL))
    if unknown or missing:
        raise RoundError(f"{path}: a plan holds the fields {sorted(PLAN)}, {sorted(OPTIONAL)} optional; "
                         f"unknown {unknown}, missing {missing}")
    wrong = [field for field, shape in PLAN.items() if field in data and not shape(data[field])]
    if wrong:
        raise RoundError(f"{path}: the fields {wrong} do not have their shapes (see rounds.py, PLAN)")
    if not set(data.get("previous", {})) <= set(data["skills"]):
        raise RoundError(f"{path}: previous names a skill the plan does not run")
    return data


def adapter(name, root=ADAPTERS):
    """The adapter module `root/<name>/adapter.py`, checked against the host contract."""
    path = Path(root) / name / "adapter.py"
    if not is_name(name) or not path.is_file():
        raise RoundError(f"{name}: no adapter at {path}")
    spec = importlib.util.spec_from_file_location(f"adapter_{name.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        host.check_adapter(module)
    except host.HostError as error:
        raise RoundError(f"{name}: {error}") from None
    if module.NAME != name:
        raise RoundError(f"{path}: the adapter names itself {module.NAME!r}, not {name!r}")
    return module


def host_version(module, **containment):
    """{"path", "sha256", "version"} of the host's program as its own jail finds it, in an empty trigger world."""
    with tempfile.TemporaryDirectory(prefix="hw-round-version-") as scratch:
        (Path(scratch) / "world").mkdir()
        contained = contain.Containment(module, "trigger", Path(scratch) / "world", {}, root=Path(scratch) / "run",
                                        code_host=None, **containment)
        found = probes.versions(contained, [module.CLI]).get(module.CLI)
    if not found:
        raise RoundError(f"{module.NAME}: its program {module.CLI} is not found in its jail")
    return found


def plan(path, repo=REPO, adapters=ADAPTERS, version=host_version, at=commit, **containment):
    """The manifest of the round the plan at `path` describes. `version` finds a host's version (`host_version`)
    and `at` the commit (`commit`); `containment` passes on to `version`."""
    data = read_plan(path)
    try:
        found, siblings, known_cases = {"cases": {}}, set(), {}
        for name, ids in data["skills"].items():
            root = Path(repo) / "evals" / "skills" / name / "cases"
            absent = [i for i in ids if not (root / i).is_dir() or (root / i).is_symlink()]
            if absent:
                raise RoundError(f"{path}: {name} has no cases {absent}")
            known = known_cases[name] = {i: cases.Case(root / i, name) for i in ids}  # only the cases it names
            found["cases"][name] = {i: known[i].sha256 for i in ids}
            siblings.update(sibling for i in ids for sibling in known[i].siblings or ())
        held = skills.folders(repo)
        found["absent"] = sorted(name for name in data["skills"] if name not in held)  # cases, no folder yet
        kinds = registry.kinds(Path(repo) / "evals" / "kinds.json")  # a kit part: the one reader, never the plan
        found["kinds"] = {name: kinds.get(name) for name in sorted(data["skills"])}
        refused = trial.refused(data, known_cases, kinds, repo) if data.get("trial") else []
        if refused:
            raise RoundError(f"{path}: " + "; ".join(refused))
        found["own_checks"] = registry.own_checks(Path(repo) / "evals" / "own-checks.json")  # a kit part
        for name in found["absent"]:
            if kinds.get(name) == "internal":  # an internal skill never runs without itself (arms.of)
                raise RoundError(f"{path}: {name} is internal and has no folder yet, so it has no arm to run")
            if name in data.get("previous", {}) or any(c.kind != "task" or c.situation in cases.SKILL_ONLY
                                                       for c in known_cases[name].values()):
                raise RoundError(f"{path}: {name} has no folder yet, so its round runs task cases without it only")
        listed = registry.situations(Path(repo) / "evals" / "situations.json")  # a kit part, hashed with the kit
        found["situations"] = {name: {"listed": listed.get(name), "cases": {
            i: c.situation for i, c in sorted(known.items()) if c.situation}} for name, known in known_cases.items()}
        offered = registry.handoffs(Path(repo) / "evals" / "handoffs.json")  # a kit part, hashed with the kit
        broken = [f"{name}: {why}" for name, known in known_cases.items()
                  for why in handoffs.problems(known, offered.get(name))]
        if broken:  # the twin rule: a faulty hand-off case changes its file only (doc 12, Hand-offs)
            raise RoundError(f"{path}: " + "; ".join(broken))
        found["handoffs"] = {name: handoffs.record(known, offered.get(name)) for name, known in known_cases.items()}
        broken = handoffs.unchecked(handoffs.takers(offered, data["skills"]), None)  # before any run is paid for
        if broken:
            raise RoundError(f"{path}: " + "; ".join(broken))
        installed = set(data["skills"]) - set(found["absent"]) | siblings  # a sibling must be held
        if "fault_case" in data:  # the fault gate installs its skill too
            chosen = data["fault_case"]
            folder = Path(repo) / "evals" / "skills" / chosen["skill"] / "cases" / chosen["case"]
            if chosen["skill"] not in held or not folder.is_dir() or folder.is_symlink():
                raise RoundError(f"{path}: fault_case is not a case of a skill the repository holds")
            planted_on = cases.Case(folder, chosen["skill"])
            if planted_on.situation in cases.SKILL_ONLY:  # the fault gate needs both arms of its case
                raise RoundError(f"{path}: fault_case runs with the skill only, so no fault can be planted on it")
            if kinds.get(chosen["skill"]) == "internal":  # nor does an internal skill's case
                raise RoundError(f"{path}: fault_case is a case of an internal skill; a team skill's case runs in "
                                 "both arms")
            found["fault_case"] = {**chosen, "sha256": planted_on.sha256}
            installed.add(chosen["skill"])
        elif not data.get("trial") and not any(name not in found["absent"] and kinds.get(name) != "internal"
                     and c.situation not in cases.SKILL_ONLY
                     for name, known in known_cases.items() for c in known.values()):
            # the fault gate plants on a case that runs in both arms, of a skill the repository holds
            raise RoundError(f"{path}: no case of a skill with a folder runs in both arms, so it names a fault_case")
        found["skills"] = {name: skill(repo, name) for name in sorted(installed)}  # every skill an arm installs
        found["previous"] = {}
        for name, earlier in sorted(data.get("previous", {}).items()):
            if not any(case.kind == "task" for case in known_cases[name].values()):
                raise RoundError(f"{path}: previous names {name}, which the plan runs no task case of")
            with previous(repo, name, earlier) as (_, kept):
                found["previous"][name] = kept
        found["release_proof"] = {n: teamrelease.proofs(repo, held[n], n, found["previous"].get(n), previous)
                                  for n in sorted(set(data["skills"]) - set(found["absent"])) if kinds.get(n) == "team"}
        for name in teamrelease.unchanged(found):  # both arms would install the same: nothing to compare
            raise RoundError(f"{path}: {name} at {found['previous'][name]['commit']} is the same as the version tested")
        import versions  # it reads the results, whose setups read the runner, which imports this module
        if not data.get("trial"):  # a trial is in no results file and compares no versions
            versions.ordered(path, repo, data["round"], data["skills"])
            found["verified"] = versions.verified(path, repo, found, known_cases)
        found["borrowed"] = borrowed.planned(repo, data["skills"])  # a kit part: refused when a folder changed
        modules = {h["adapter"]: adapter(h["adapter"], adapters) for h in data["hosts"]}
        return {
            "round": data["round"],
            "plan": data,
            "plan_sha256": cases.sha256_file(Path(path)),
            "commit": at(repo),
            "kit": kit.digest(repo),
            "pinned": True,  # every round from now on pins its task runs' load (arms.pinned)
            **({"trial": True} if data.get("trial") else {}),  # the without-skill arm only (arms.of)
            **found,
            "adapters": {name: tracked_digest(Path(adapters) / name) for name in modules},
            "hosts": {h["adapter"]: {"version": version(modules[h["adapter"]], **containment),
                                     "model": h["model"]} for h in data["hosts"]},
        }
    except (CaseError, kit.KitError, contain.ContainmentError, borrowed.BorrowedError) as error:
        raise RoundError(f"{path}: {error}") from None


def write(record, store, repo=REPO):
    """Write a round's manifest to `store`, read it back and return its path. A round's manifest is written once:
    the same manifest again is kept, and a different one is refused."""
    text = json.dumps(record, indent=2, sort_keys=True) + "\n"
    try:
        (kit.store_folder(store, repo) / record["round"]).mkdir(parents=True, exist_ok=True)
        folder = kit.store_folder(Path(store) / record["round"], repo)  # the round's folder, resolved, is outside too
    except kit.KitError as error:
        raise RoundError(str(error)) from None
    target = folder / MANIFEST
    fresh = folder / f".{MANIFEST}.{os.getpid()}"
    fresh.write_text(text)
    try:
        os.link(fresh, target)  # makes the manifest only where no entry has its name; it never replaces one
    except FileExistsError:
        pass
    finally:
        fresh.unlink()
    try:
        kept = manifest.kind(manifest.entry(target)) == "file" and target.read_bytes() == text.encode()
    except manifest.Unreadable:
        kept = False
    if not kept:  # read back, so another manifest, a link or a half-written file at its name is refused
        raise RoundError(f"{target}: round {record['round']} already has another manifest; a changed input is "
                         f"a new round")
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(prog="rounds.py", description="Plan an eval round.")
    commands = parser.add_subparsers(dest="command", required=True)
    planning = commands.add_parser("plan", help="write the round's manifest to the store")
    planning.add_argument("plan", help="the plan file")
    planning.add_argument("--store", required=True, help="the round store, outside the working tree")
    planning.add_argument("--host-path", action="append", default=[], dest="host_paths",
                          help="a host's install under the operator's home, which its jail may mount (repeatable)")
    running = commands.add_parser("run", help="take a planned round through its gates (gates.py)")
    running.add_argument("round", help="the round's name")
    running.add_argument("--store", required=True, help="the round store the round was planned in")
    running.add_argument("--host-path", action="append", default=[], dest="host_paths",
                         help="a host's install under the operator's home, which its jail may mount (repeatable)")
    running.add_argument("--seed", type=int, help="the seed that places the faults; a new one when not given")
    trying = commands.add_parser("trial", help="plan and run a trial of new task cases (trial.py)")
    trying.add_argument("plan", help="the trial's plan file, which says \"trial\": true")
    trying.add_argument("--store", required=True, help="the round store, outside the working tree")
    trying.add_argument("--host-path", action="append", default=[], dest="host_paths",
                        help="a host's install under the operator's home, which its jail may mount (repeatable)")
    trying.add_argument("--seed", type=int, help="the seed of the grading order; a new one when not given")
    publishing = commands.add_parser("results", help="copy a finished round's labels into evals/results (results.py)")
    publishing.add_argument("round", help="the round's name")
    publishing.add_argument("--store", required=True, help="the round store the round ran in")
    publishing.add_argument("--archive", required=True, help="the tar file of the round's store folder")
    args = parser.parse_args(argv)
    try:
        if args.command in ("plan", "trial"):
            record = plan(args.plan, host_paths=args.host_paths)
            if bool(record.get("trial")) != (args.command == "trial"):
                raise RoundError(f"{args.plan}: a plan with \"trial\": true is run by round trial, and only it")
            print(write(record, args.store))
        elif args.command == "results":
            import results
            try:
                written = results.publish(Path(args.store) / args.round, args.archive, REPO / "evals" / "results")
            except results.ResultsError as error:
                raise RoundError(error) from None
            for path in written:  # each file, and how each of its rounds sets beside the one before
                print("\n".join([str(path), *(f"  {line}" for line in results.recorded(path.parent, path.stem)[
                    "compared"])]))
        if args.command in ("run", "trial"):  # one path runs a round or a trial, a resumed one too
            import endings
            import gates  # it imports this module, so only when a round runs
            name = record["round"] if args.command == "trial" else args.round
            gates.read(args.store, name)  # a planned round, before its folder is read
            for line in endings.resumed(kit.store_folder(args.store, REPO) / name / "attempts", name):
                print(line, file=sys.stderr, flush=True)  # why the last attempt ended, before this one starts
            attempt = gates.run(args.store, name, seed=args.seed, host_paths=args.host_paths)
            print(json.dumps(attempt, indent=1, sort_keys=True))
    except RoundError as error:
        print(f"round: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
