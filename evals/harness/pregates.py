"""The gates of a round before any run (doc 11, Gates of a round): the kit check, the lint, the probes and the
faults. `gates.py` runs them in order with the gates that follow; what each checks is listed there.

One rule: a gate before any run reads only the round's manifest and what the gates before it found, and the first
that fails stops the round with its reason (`Stop`).

Standard library only.
"""

import contextlib
import json
import os
import random
import secrets
import shutil
import tempfile
from pathlib import Path

import arms
import faults
import kit
import lint
import probes
import rounds
import runs
import sources
from cases import Case, CaseError


class Stop(rounds.RoundError):
    """A gate that failed, with its reason and what it found, which the attempt record keeps."""

    def __init__(self, reason, outcome):
        super().__init__(reason)
        self.outcome = outcome


def kit_check(r):
    approved = kit.check(r.store, r.repo)
    if approved != r.record["kit"]:
        raise rounds.RoundError(f"the approved kit {approved} is not the kit the manifest hashed {r.record['kit']}")
    return {"approved": approved}


def lint_gate(r):
    measuring, data = lint.eval_texts(r.repo)
    problems = []
    for host, module in r.modules.items():
        for (skill, case_id), case in r.cases.items():
            # Each arm that installs a version of the skill is linted with that version's text and the upstream
            # copy recorded in the same tree, the round's checkout or the previous version's commit. A skill with no
            # folder yet is linted once, with no text of its own. The text of every borrowed skill an arm of the
            # case installs is protected in each, so no world holds a passage every arm would then get.
            others = list((runs.mapped(r.record, case, r.repo) or {}).values())
            for arm in [a for a in arms.of(r.record, case) if arms.mine(a)] or arms.of(r.record, case)[:1]:
                with tempfile.TemporaryDirectory(prefix="hw-lint-") as out, contextlib.ExitStack() as stack:
                    try:
                        skill_dir, tree = None, r.repo
                        if arms.ours(arm) == arms.EARLIER:
                            kept = r.record["previous"][skill]
                            skill_dir, read = stack.enter_context(sources.previous(r.repo, skill, kept["commit"],
                                                                                  kept["sha256"]))
                            tree = skill_dir.parents[len(Path(read["path"]).parts) - 1]
                        upstream = lint.texts(tree / "evals" / "skills" / skill / "upstream")
                        found = lint.lint_case(case, module, out, r.skills, skill_dir, upstream, measuring,
                                               r.repo, data, others)
                    except (CaseError, rounds.RoundError, runs.RunError) as error:
                        found = [str(error)]
                problems += [f"{host}, {skill}/{case_id}, {arm}: {problem}" if arms.ours(arm) == arms.EARLIER
                             else f"{host}, {skill}/{case_id}: {problem}" for problem in found]
    if problems:
        raise Stop("; ".join(problems), {"problems": problems})
    return {"cases": len(r.cases), "hosts": len(r.modules)}


def installed(r):
    """{"lines", "bytes"} of the longest `SKILL.md` the round installs (`probes.length`): each skill its manifest
    records, each previous version and each borrowed skill, the length the pinned-load probe's skill must reach."""
    with contextlib.ExitStack() as stack:
        paths = [r.skills[name] / "SKILL.md" for name in sorted(r.record["skills"])]
        paths += [r.repo / one["path"] / "SKILL.md" for _, entry in sorted(r.record.get("borrowed", {}).items())
                  for _, one in sorted(entry["folders"].items())]
        for name, kept in sorted(r.record.get("previous", {}).items()):
            folder, _ = stack.enter_context(sources.previous(r.repo, name, kept["commit"], kept["sha256"]))
            paths.append(folder / "SKILL.md")
        return probes.length(paths)


def probe_gate(r):
    tools = sorted({tool for case in r.cases.values() for tool in case.tools})
    longest = installed(r)
    not_run, drift = {}, {}
    for host, module in r.modules.items():
        made = []
        with tempfile.TemporaryDirectory(prefix="hw-p-") as scratch:  # the probes' homes, kept until scrubbed
            try:
                found = probes.probe_host(module, scratch, tools=tools, model=r.model(host), timeout=r.timeout,
                                          made=made, length=longest, **r.containment)
            finally:  # a probe that raised made containments too, whose words its error may carry
                r.keep(made)
        found = json.loads(r.quiet(json.dumps(found)))  # its reasons and drift record, as they may be kept
        if found["not run"]:
            not_run[host] = found["not run"]
        else:
            r.hosts[host] = {"drift": _pin(r.folder / "drift" / f"{host}.json", found["drift"])}
            drift[host] = "the round's" if r.hosts[host]["drift"] == found["drift"] else found["drift"]
            if r.hosts[host]["drift"]["tools"] != found["drift"]["tools"]:  # only own files may differ by name
                raise Stop(f"{host}: its tools are not the round's", {"not run": not_run, "drift": drift})
    if not r.hosts:
        raise Stop("no host passed its probes", {"not run": not_run})
    return {"passed": sorted(r.hosts), "not run": not_run, "drift": drift}


def faults_gate(r):
    entries, rng = faults.load(r.repo / "evals" / "faults" / "harness.json"), random.Random(r.seed)
    found, missed = {}, []
    # Every fault needs a skill's files, so faults are planted on a case of a skill the repository holds: the plan's
    # `fault_case`, or else one of the round's own that runs in both arms, chosen by the seed.
    chosen = r.record.get("fault_case")
    held = sorted(k for k, case in r.cases.items()
                  if {None, arms.CURRENT} <= set(map(arms.ours, arms.of(r.record, case))))
    for host, passed in r.hosts.items():
        if chosen:
            case = Case(r.repo / "evals" / "skills" / chosen["skill"] / "cases" / chosen["case"], chosen["skill"])
            if case.sha256 != chosen["sha256"]:
                raise Stop(f"fault_case {chosen['skill']}/{chosen['case']} changed since the round was planned", {})
        else:
            case = r.cases[rng.choice(held)]
        kept = r.folder / "faults" / f"{r.seed}-{secrets.token_hex(4)}" / host
        # Plants and runs under a short temporary folder, as every jail's socket path must stay short; each fault's
        # bundles are copied to the store for the judges.
        with tempfile.TemporaryDirectory(prefix="hw-f-") as scratch:
            setup = faults.Setup(r.modules[host], case, r.skills, scratch, passed["drift"],
                                 model=r.model(host), host_version=r.version(host)["version"], timeout=r.timeout,
                                 repo=r.repo, record=r.record, **r.containment)
            found[host] = []
            for entry in entries:
                result = faults.run(entry, setup, f"{r.seed}:{host}:{entry['id']}")
                bundles = []
                for number, bundle in enumerate(result["bundles"]):
                    bundles.append(kept / entry["id"] / str(number))
                    shutil.copytree(bundle, bundles[-1], symlinks=True)
                outcome = {k: result[k] for k in ("id", "place", "caught", "reason", "seen")}  # scrubbed by `run`
                found[host].append({**outcome, "bundles": [str(b) for b in bundles]})
                if not result["caught"]:
                    missed.append(f"{host}, {entry['id']} at {result['place']}: {result['reason']}")
    if missed:
        raise Stop("faults missed: " + "; ".join(missed), found)
    return found


def _pin(path, record):
    """The record at `path`, written there first when there is none: written once, never replaced."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_name(f".{path.name}.{os.getpid()}")
    fresh.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    try:
        os.link(fresh, path)  # makes the record only where no entry has its name
    except FileExistsError:
        pass
    finally:
        fresh.unlink()
    if path.is_symlink() or not path.is_file():
        raise rounds.RoundError(f"{path}: not a regular file")
    return json.loads(path.read_text())
