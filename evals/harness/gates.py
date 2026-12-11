"""The gates of a round (doc 11, Gates of a round): `round run` takes a planned round through its gates in order.

One rule: a round goes through `GATES` in order, each gate reads only the round's manifest and what the gates before
it found, and the first gate that fails stops the round with its reason. Each gate's outcome is written to the
round's attempt record as the gate ends, that of the gate that stopped the round too (`Stop`), so every gate a round
ran can be read back from the store. Every way an attempt ends, a caught signal too, writes why to the record before
the process exits (`endings`). Everything the round writes or reports passes one scrub (`Round.quiet`): the
canaries and credentials of every containment its gates made, taken while its home is still there (`Round.keep`).

- `kit check`: the measuring kit matches the judges' approval (`kit.check`), and it is the kit the manifest hashed.
- `lint`: every planned case passes world lint (`lint.lint_case`) on every host.
- `probe`: each host passes every probe and the tools and drift probe (`probes.probe_host`). A host that fails is
  `not run` for the round, with its reasons; the round stops only when no host passed. The drift record of the
  first attempt a host passed is the round's, kept in the store (`drift/<host>.json`) and used by every later
  attempt, as a host's own files can differ by name from one empty run to the next and the record is in each run's
  key. Tools that are not the round's stop it.
- `faults`: every fault of the catalogue (`faults.load`) is planted on each host that passed its probes, at a place
  the round's seed chooses, and every one must be caught. The bundles of its runs are copied to the store.
- `run`: every planned run of each host that passed (`runs.run`), cases and arms interleaved (`order`), each with
  the host's version measured just before it, so a host that changed during the round voids its runs. A run that
  is kept, made, void, empty or not loaded does not stop the round; a canary, a failed audit or a broken run does.
  The gate's report gives why each slot is void, empty or not loaded, marks each pinned run (`arms.pinned`), and
  gives each backstopped run's shorter backstop matches. After each run, and once more at the end, it stops the
  round as a harness fault when the pinned tries can no longer end at or under the load line (`loadstop.broken`):
  the pin is broken, not the skill (doc 12, Proven use).
- `check`: every expectation that has a check is decided on the bundle of each kept or made run
  (`checks.decide`), with the check library of the round's commit. The verdicts are written beside the bundle
  (`checks.json`, one per expectation, null for one with no check), and what no check decided is kept for the
  graders (`grading.questions`). The stop pair's checks are decided too and written beside them (`reported`),
  never counted or asked (`stoppair.py`), and so is the check of each pair that takes the skill's output
  (`taken`, `handoffs.takers`). A check that breaks stops the round.
- `grade`: what no check decided, answered by blind panels of graders with the goldens mixed in, each page's
  grading written to the attempt's own folder (`grades.grade_gate`).
- `extra runs`: while a measure or floor is `too close`, 3 more runs of each split case it reads, in each arm it
  reads, through the run, check and grade steps above, at most as many as the plan's `extra_runs` allows
  (`extras.extra_gate`). The fault gate's planted runs are never extended.
- `label`: the labels of 10 · Skills for each skill on each host, computed from the store alone and written to
  `labels/<attempt>.json` (`labels.label_gate`).
- `remakes`: the slots the attempt owes a remake (`remakes.owed`): a first void, or a run whose own page is not
  settled, which it marks. When it returns any, the round starts its next attempt by itself, with the same seed, and
  that attempt remakes each one; `run` returns the last attempt's record (doc 12, Remakes).

A trial (`trial.py`) goes through `TRIAL_GATES`: the kit check, lint, probe, run, check and grade gates above, then
`trial`, the graders' agreement per question (`trial_gate`). `run` picks them by the manifest's `trial` flag.

The store gate follows in a later step. Every gate runs again when a round is run again,
as each proves the kit and the hosts as they are now; only runs (`runs.run`) and their grades
(`grades.KEPT`) are kept.

Run from the repository root:

    python3 evals/harness/rounds.py run ROUND --store DIR [--host-path PATH ...] [--seed N]

Standard library only.
"""

import datetime
import json
import os
import secrets
from pathlib import Path

import agreement
import arms
import checks
import endings
import extras
import grader
import grades
import grading
import handoffs
import kit
import labels
import loadstop
import registry
import remakes
from pregates import Stop, faults_gate, kit_check, lint_gate, probe_gate
import rounds
import runs
import scrub
import skills
import sources
import trial
from cases import REPO, Case


class Round:
    """A planned round as its gates see it: the manifest `record`, its adapters and cases, the hosts that passed
    their probes (`hosts`: name: {"drift"}), the runs the run gate gave (`runs`), what no check decided of each
    (`asked`: run key: questions), and the options of every host run."""

    def __init__(self, record, store, repo=REPO, adapters=rounds.ADAPTERS, seed=None, timeout=runs.TIMEOUT,
                 version=rounds.host_version, grade=grader.grade, **containment):
        self.record, self.store, self.repo, self.timeout = record, store, Path(repo), timeout
        self.folder = kit.store_folder(store, repo) / record["round"]
        self.seed = secrets.randbelow(2 ** 32) if seed is None else seed
        self.containment, self.hosts, self.runs, self.asked = containment, {}, [], {}
        self.attempt = None  # the name of the attempt (`run`)
        self.tokens, self.secrets = set(), set()  # of every containment the gates made (`keep`)
        self.modules = {name: rounds.adapter(name, adapters) for name in sorted(record["hosts"])}
        self.skills = skills.folders(self.repo)  # {name: folder}: where every gate reads each skill
        root = self.repo / "evals" / "skills"
        self.cases = {(skill, i): Case(root / skill / "cases" / i, skill)
                      for skill in sorted(record["cases"]) for i in sorted(record["cases"][skill])}

        self.measure = version  # a host's version as its jail finds it now (`rounds.host_version`)
        self.grade = grade  # one grader run of one page (`grader.grade`)

    def model(self, host):
        return self.record["hosts"][host]["model"]

    def keep(self, made):
        """Remember the canaries and credentials of the containments `made`, while their homes are still there, so
        a credential a host refreshed in its home is known after the home is gone."""
        for contained in made:
            self.tokens.update(contained.tokens)
            self.secrets.update(scrub.credentials(contained))

    def quiet(self, text):
        """`text` with every canary and credential the round has kept (`keep`) replaced."""
        return scrub.Scrub(self.tokens, self.secrets).quiet(text)

    def write(self, path, data):
        """Write `data` to the round's file at `path`, scrubbed (`quiet`)."""
        _write(path, data, self.quiet)

    def version(self, host):
        return self.measure(self.modules[host], **self.containment)


def order(record, hosts, cases, extra=None, steps=None):
    """Every planned run of `hosts`, as (host, skill, case id, arm, number): for each number, each case in turn,
    its arms (`arms.of`, from `cases` by (skill, case id)) one after the other, the arm that goes first turning
    from case to case and number to number. With `extra` ({(host, skill, case id, arm): the runs it has}), the
    `steps` next runs of each of those slots only, in the same turn (`extras.extra_gate`): one order for both."""
    planned = [(skill, i) for skill in sorted(record["cases"]) for i in sorted(record["cases"][skill])]
    for step in range(1, (steps or record["plan"]["runs"]) + 1):
        for index, (skill, case_id) in enumerate(planned):
            names = arms.of(record, cases[(skill, case_id)])
            turn = (step + index + 1) % len(names)  # the first arm moves on by one each case and number
            for arm in names[turn:] + names[:turn]:
                for host in sorted(hosts):
                    if extra is None:
                        yield host, skill, case_id, arm, step
                    elif (host, skill, case_id, arm) in extra:
                        yield host, skill, case_id, arm, extra[(host, skill, case_id, arm)] + step


def run_gate(r):
    return run_slots(r, list(order(r.record, r.hosts, r.cases)))


def run_slots(r, slots, before=()):
    """Make `slots` in order (`run_one`), for the run gate and each extra pass alike: after each, the load stop over
    the runs `before` and those made, with the pinned slots of `slots` not yet run (`pinned_stop`)."""
    made = []
    left = sum(arms.pinned(r.record, r.cases[(skill, case_id)], arm) for _, skill, case_id, arm, _ in slots)
    for slot in slots:
        made.append(run_one(r, *slot))
        left -= bool(made[-1].get("pinned"))
        pinned_stop(r, [*before, *made], left)
    return made


def run_one(r, host, skill, case_id, arm, number):
    """One run of the round `r`, as the run gate reports it, kept in `r.runs` with its bundle."""
    result = runs.run(r.record, r.store, r.cases[(skill, case_id)], arm, host, number, r.modules[host],
                      r.hosts[host]["drift"], r.version(host), timeout=r.timeout, repo=r.repo, **r.containment)
    made = {"host": host, "skill": skill, "case": case_id, "arm": arm, "number": number, "key": result["key"],
            "status": result["status"]}
    if result.get("reason"):  # why a slot is void, empty or not loaded, such as a backstop hit, for a judge
        made["reason"] = result["reason"]
    if arms.pinned(r.record, r.cases[(skill, case_id)], arm):
        made["pinned"] = True
    short = Path(result["bundle"]).parent / runs.SHORT if result.get("bundle") else None
    if short and short.is_file():  # the backstop's shorter matches, listed and never a void
        made["backstop"] = json.loads(short.read_text())["short"]
    r.runs.append({**made, "bundle": result.get("bundle")})
    return made


def pinned_stop(r, made, left=0):
    """Stop the round as a harness fault once the pinned tries of `made` cannot end under the line (`loadstop`)."""
    pinned = [m for m in made if m.get("pinned")]  # counted by try, as the pinned-load rate counts them
    missed = sum(runs.misses(r.folder / "runs" / m["key"]) for m in pinned)
    tries = missed + sum(m["status"] in ("kept", "made") for m in pinned) + sum(
        runs.unsettled(r.folder / "runs" / m["key"]) for m in pinned)  # a first try set aside for its remake loaded
    if loadstop.broken(missed, tries, left):
        raise Stop(f"harness fault: {missed} of {tries} pinned tries are not loaded, so the pin is broken, "
                   "not the skill", made)


def check_gate(r):
    return [check_one(r, made) for made in r.runs if made["status"] in ("kept", "made")]


def check_one(r, made):
    """The check verdicts of one kept or made run, written beside its bundle; what no check decided goes to
    `r.asked` for the graders."""
    library = checks.library(r.repo / "evals" / "checks")
    case = r.cases[(made["skill"], made["case"])]
    bundle = checks.Bundle.load(made["bundle"])
    verdicts = [checks.decide(e["check"]["name"], bundle, e["check"].get("args", {}), library)
                if "check" in e else None for e in case.expectations]
    r.asked[made["key"]] = grading.questions(case.expectations, verdicts)
    # The stop pair is reported beside the verdicts, never counted or asked (stoppair.py).
    reported = [checks.decide(e["check"]["name"], bundle, e["check"]["args"], library)
                for e in getattr(case, "reported", [])]
    # Each pair that takes the skill's output checks a task run's output, reported only (handoffs.takers), from the
    # kit as it is: the round's, which the kit check holds, or a relabel's.
    pairs = handoffs.takers(registry.handoffs(r.repo / "evals" / "handoffs.json"), [made["skill"]])
    taken = {taker: checks.decide(pair["check"]["name"], bundle, pair["check"].get("args", {}), library)
             for taker, pair in pairs.get(made["skill"], {}).items() if case.kind == "task"}
    r.write(Path(made["bundle"]).parent / "checks.json", {"verdicts": verdicts, "reported": reported,
                                                           "taken": taken})
    outcomes = [v["outcome"] for v in verdicts if v]
    return {"key": made["key"], **{o: outcomes.count(o) for o in checks.OUTCOMES},
            "asked": [question["id"] for question in r.asked[made["key"]]]}


def trial_gate(r):
    """The trial gate of the trial `r`: the graders' agreement on each question its grade gate asked, over the runs it
    graded (`agreement.questions`), with the questions too few pages answered (`trial.short`). It stops unless
    every case has its runs on every host (`trial.missing`)."""
    graded = [made for made in r.runs if made["status"] in ("kept", "made") and r.asked[made["key"]]]
    found = agreement.questions(r.folder, r.attempt, graded)
    found["short"] = trial.short(found)
    absent = trial.missing(r.runs, r.hosts, r.record["cases"])
    if absent:
        raise Stop("a trial shows nothing without its runs: " + "; ".join(absent), found)
    return found


GATES = (("kit check", kit_check), ("lint", lint_gate), ("probe", probe_gate), ("faults", faults_gate),
         ("run", run_gate), ("check", check_gate), ("grade", grades.grade_gate), ("extra runs", extras.extra_gate),
         ("label", labels.label_gate), (remakes.GATE, remakes.remakes_gate))
TRIAL_GATES = (("kit check", kit_check), ("lint", lint_gate), ("probe", probe_gate), ("run", run_gate),
               ("check", check_gate), ("grade", grades.grade_gate), ("trial", trial_gate))


def read(store, name, repo=REPO):
    """The manifest of round `name` in `store`, as `rounds.write` wrote it."""
    if not rounds.is_name(name):
        raise rounds.RoundError(f"{name!r}: not a round's name")
    try:
        path = kit.store_folder(Path(store) / name / rounds.MANIFEST, repo)
        if not path.is_file():
            raise rounds.RoundError(f"{path}: round {name} has no manifest; plan it first")
        return json.loads(path.read_text())
    except (kit.KitError, OSError, ValueError) as error:
        raise rounds.RoundError(f"round {name}: its manifest cannot be read: {error}") from None


def run(store, name, repo=REPO, adapters=rounds.ADAPTERS, gates=None, at=None, **options):
    """Take round `name` of `store` through `gates` in order (by default `GATES`, or `TRIAL_GATES` for a trial),
    from the repository `repo` at the round's commit, or at `at`, a relabel's (`relabel.py`). Return the attempt
    record, that of the next attempt when this one owes remakes (`remakes.owing`); raise RoundError, naming the
    gate, at the first gate that fails."""
    record = read(store, name, repo)
    gates = gates or (TRIAL_GATES if record.get("trial") is True else GATES)
    if sources.commit(repo) != (at or record["commit"]):
        raise rounds.RoundError(f"{repo} is not at round {name}'s commit {record['commit']}")
    r = Round(record, store, repo, adapters, **options)
    started = datetime.datetime.now(datetime.timezone.utc)
    attempt = {"round": name, "seed": r.seed, "started": started.isoformat(timespec="seconds"), "gates": []}
    path = endings.claim(r.folder / "attempts")  # a new name for every attempt, in the order they start
    r.attempt = path.stem  # names what this attempt alone writes, such as its grades
    gate = None
    with endings.signals(path, attempt, lambda: gate, r.quiet):  # every end writes why (`endings.end`)
        try:
            for gate, step in gates:
                try:
                    outcome = step(r)
                except Exception as error:  # any error stops the round at this gate, with its reason
                    reason = r.quiet(str(error) if isinstance(error, Stop) else f"{type(error).__name__}: {error}")
                    stopped = {"gate": gate, "passed": False, "reason": reason}
                    reason = r.quiet(str(error))
                    attempt["gates"].append({**stopped, **({"outcome": error.outcome} if isinstance(error, Stop)
                                                           else {})})
                    endings.end(path, attempt, f"stopped at the {gate} gate: {stopped['reason']}", r.quiet)
                    raise rounds.RoundError(f"round {name} stopped at the {gate} gate: {reason}") from error
                attempt["gates"].append({"gate": gate, "passed": True, "outcome": outcome})
                _write(path, attempt, r.quiet)
            endings.end(path, attempt, endings.PASSED, r.quiet)
        except BaseException as error:  # an exit or an interrupt not caught as a signal: why, before it goes on
            said = f": {error}" if str(error) else ""
            endings.end(path, attempt, f"{type(error).__name__} during the {gate} gate{said}", r.quiet)
            if isinstance(error, endings.Ended):
                raise rounds.RoundError(f"round {name} {error}") from None
            raise
    if remakes.owing(attempt):  # the round goes on: its next attempt remakes each owed slot (`remakes`)
        return run(store, name, repo, adapters, gates, at, **{**options, "seed": r.seed})
    return json.loads(r.quiet(json.dumps(attempt)))


def _write(path, data, quiet):
    """Write `data` to `path` as JSON, whole: written beside it, then moved over it."""
    fresh = path.with_name(f".{path.name}")
    fresh.write_text(quiet(json.dumps(data, indent=1, sort_keys=True)) + "\n")
    os.replace(fresh, path)
