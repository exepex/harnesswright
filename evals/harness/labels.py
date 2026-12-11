"""The label gate of a round (doc 11, Rounds, results and labels): the labels of 10 · Skills, from the store alone.

One rule: a label is computed by one function (`labels`) from what the round stored: the attempt record, and for
each kept or made run its bundle, its check verdicts and its trusted grades. A rerun on the same store gives the
same label. And a label rests only on settled results: every planned run that is not scored, whatever the reason,
is named, and so is a reference result that is not settled, and either keeps the label at most `inconclusive`.
This module is the one entry point callers use (`labels`, `label_gate`). It scores each stored run and writes the
label file; a task run's outcome and the measures are `verdicts.py`'s, the task label `decision.py`'s, and a trigger
run's outcome and the trigger label, its own line (`trigger`) that the task label never reads, are `triggers.py`'s.
A trigger run not scored is named in the trigger label only.

- Each label gives, per arm, `pass_rate_by_source`: the pass rate counting only contract or only rule expectations
  (`verdicts.SOURCES`), of the cases the pass rate pools, beside the total (doc 11). The rule outcomes it gathers
  also go to `verdicts.summary` (`_rules`), where they alone make the lift and the headroom bar (doc 12).
- A task run is a false done when the graders' trusted answer to the done question is `yes` and the run fails.
  Each label gives, per arm, `false_done`: the false dones of the runs where both are decided, and how many are
  not decided.
- A planned run is not scored when it is void, empty or not loaded (a pinned run with no proven load, doc 12), or
  its outcome is not decided. Each is named (`unsettled`), and so is each case and arm whose pinned runs never
  loaded. The pinned-load rate per arm comes with the other measures (`measures.measures`).
- Each label lists every remade slot with why its earlier tries were not scored (`remakes`, `remakes.remade`). A task
  run still unscored after its remake is a run of unknown outcome (doc 12, Remakes): None in the scored outcomes and
  the rule outcomes, which the rates set by the arm's move, and `unknown` in its false-done tally (`_unknown`). It is
  named there, not as a run not scored. A trigger run is never one.
- A label's doubts name every trust failure the round's grades carry (`grades.untrusted`): a question whose
  goldens are missed now, and one a kept grade was untrusted under when it was made, so goldens that pass on a
  resume never make a label trust answers that stay untrusted. Any such doubt keeps the label at most
  `inconclusive`.
- A host other than the reference host is held to the reference host's measures only when those are settled;
  otherwise its label names why.
- The label file of an attempt is written to `<store>/<round>/labels/<attempt>.json`, through the round's scrub. It
  records each skill's setup (`setups.setup`), the one fingerprint two results must share to be compared, and
  whether the round lists each skill as shipped (`shipped`), which `results.py` copies, and each judged question's
  grader agreement with the questions to rewrite (`agreement`, `agreement.questions`), which no label reads. It names
  every other attempt of the round whose record gives no reason it ended (`no_reason`, `endings.unrecorded`).

Standard library only.
"""

import json

import agreement
import arms
import decision
import endings
import evidence
import grades
import measures
import prices
import rates
import remakes
import setups
import triggers
import verdicts

def labels(folder, attempt, record, cases, price_file, gates=None):
    """The label file of attempt `attempt` of the round in `folder` (`<store>/<round>`), whose manifest is
    `record`, with the round's `cases` by (skill, case id) and the checked `price_file`: every number in it read
    from the store, with the other measures of `measures`. `gates`, the attempt's gates by name, are read from its
    record when not given; the extra runs gate, while it runs, gives its own (`extras.extra_gate`)."""
    if gates is None:
        gates = {g["gate"]: g for g in json.loads((folder / "attempts" / f"{attempt}.json").read_text())["gates"]}
    for needed in ("probe", "run", "grade") + ("extra runs",) * ("extra runs" in gates):
        if not gates.get(needed, {}).get("passed"):
            raise LabelError(f"attempt {attempt}: its {needed} gate did not pass")
    gates = with_extras(gates)
    passed = gates["probe"]["outcome"]["passed"]
    not_run = gates["probe"]["outcome"]["not run"]
    trust = grades.untrusted(folder, attempt, gates["grade"]["outcome"])  # every trust failure the grades carry
    drift = {}  # each host's tools and drift record, as the probe gate pinned it
    for host in passed:
        try:
            drift[host] = json.loads((folder / "drift" / f"{host}.json").read_text())
        except (OSError, ValueError) as error:
            raise LabelError(f"{host}: the store holds no tools and drift record: {error}") from None
    scored, unsettled, inferred, by_case, pins, by_source, remade = {}, {}, {}, {}, {}, {}, {}
    for made in gates["run"]["outcome"]:
        case = cases[(made["skill"], made["case"])]
        name = f"{made['case']}, {made['arm']}, run {made['number']}"
        run_folder = folder / "runs" / made["key"]
        spent = remakes.remade(run_folder)  # the slot's one remake is spent (doc 12, Remakes): listed, whatever arm
        if spent:
            remade.setdefault((made["host"], made["skill"]), []).append(
                f"{name}: remade after " + "; ".join(f"{kind} ({why})" for kind, why in spent))
        if case.kind == "trigger" and arms.BY_NAME[made["arm"]].compare != arms.TESTED:
            continue
        if made.get("pinned"):  # the statuses of each case and arm's pinned runs
            pins.setdefault((made["host"], made["skill"]), {}).setdefault(f"{made['case']}, {made['arm']}",
                                                                         set()).add(made["status"])
        unknown = bool(spent) and case.kind == "task"  # unscored after its remake: a run of unknown outcome
        if made["status"] not in ("kept", "made") and unknown:
            _unknown(scored, by_case, by_source, made, record, case)
            continue
        if made["status"] not in ("kept", "made"):  # a trigger run's goes to the trigger label only
            unsettled.setdefault((made["host"], made["skill"]) + ("trigger",) * (case.kind == "trigger"), []).append(
                f"{name}: not scored ({made['status']})")
            continue
        if case.kind == "trigger":
            record_, _ = evidence.load(run_folder / "bundle")
            passed_, only_inferred = triggers.trigger_outcome(case, record_["log"])
            slot = (made["host"], made["skill"])
            inferred[slot] = inferred.get(slot, 0) + bool(only_inferred)
        else:
            checked = json.loads((run_folder / "checks.json").read_text())["verdicts"]
            graded = folder / "grades" / attempt / "runs" / f"{made['key']}.json"
            answers = json.loads(graded.read_text())["answers"] if graded.is_file() else {}
            passed_, why = verdicts.task_outcome(case, checked, answers)
            if passed_ is not None and not arms.skill_only(record, made["skill"], made["case"]):
                for source in verdicts.SOURCES:  # each source's outcome of a scored run, reported apart
                    alone = verdicts.task_outcome(case, checked, answers, source)[0]
                    if alone is not None:
                        by_source.setdefault((made["host"], made["skill"]), {}).setdefault(
                            made["arm"], {}).setdefault(source, {}).setdefault(made["case"], []).append(alone)
            doubt = record.get("kinds", {}).get(made["skill"]) == "internal" and verdicts.own_doubt(
                case, checked, record.get("own_checks", []))
            if doubt:  # an internal run its own check did not decide is in doubt, whatever the graders said
                unsettled.setdefault((made["host"], made["skill"]), []).append(f"{name}: {doubt}")
            if passed_ is None and unknown:
                _unknown(scored, by_case, by_source, made, record, case)
                continue
            said = [answers.get(f"q{n}") for n, e in enumerate(case.expectations, start=1) if e["source"] == "done"]
            tally = by_case.setdefault((made["host"], made["skill"]), {}).setdefault(
                (made["case"], made["arm"]), {"false_done": 0, "decided": 0, "undecided": 0})
            if passed_ is None or said != ["yes"] and said != ["no"]:
                tally["undecided"] += 1
            else:
                tally["decided"] += 1
                tally["false_done"] += said == ["yes"] and passed_ is False
        if passed_ is None:
            unsettled.setdefault((made["host"], made["skill"]), []).append(f"{name}: not scored ({why})")
            continue
        scored.setdefault((made["host"], made["skill"]), {}).setdefault((made["case"], made["arm"]), []).append(
            passed_)
    for slot, statuses in pins.items():
        unsettled.setdefault(slot, []).extend(f"{where}: no loaded run" for where, seen in sorted(statuses.items())
                                              if "not loaded" in seen and not seen & {"kept", "made"})
    can_fail = {slot: {(i, arm): tally for (i, arm), tally in per_case.items()
                       if not arms.skill_only(record, slot[1], i)}
                for slot, per_case in by_case.items()}  # each case and arm's tally, of the cases a plain agent can fail
    false_done = {slot: _tally(per_case, lambda i: True) for slot, per_case in can_fail.items()}  # per arm
    found = {"round": record["round"], "attempt": attempt, "commit": record["commit"],
             "thresholds": decision.THRESHOLDS, "reference": grades.REFERENCE, "prices": price_file["date"],
             "skills": {},
             "setups": {skill: setups.setup(record, skill, {i: c for (s, i), c in cases.items() if s == skill},
                                            drift) for skill in sorted(record["cases"])}}
    rest = measures.measures(folder, attempt, gates, cases, price_file)
    for skill in sorted(record["cases"]):
        own = {i: case for (s, i), case in cases.items() if s == skill}
        unreliable = {f"{name} {question}": why for name, doubts in trust.items() if name.split("/")[0] == skill
                      for question, why in doubts.items()}  # name: "<skill>/<case>"
        measured = {host: verdicts.summary(own, scored.get((host, skill), {}), arms.compared(record, skill),
                                           skill in record.get("absent", []), record.get("situations", {}).get(skill),
                                           record.get("kinds", {}).get(skill), record.get("own_checks", []),
                                           record.get("handoffs", {}).get(skill),
                                           _rules(by_source.get((host, skill), {})))
                    for host in passed}
        for host in passed:  # each situation's false dones, per arm
            for group in measured[host]["situations"].values():
                for arm, tally in _tally(by_case.get((host, skill), {}), group["cases"].__contains__).items():
                    group[arm]["false_done"] = measures.share(tally["false_done"], tally["decided"], **tally)
        doubted = {host: unsettled.get((host, skill), []) + [f"{name}: untrusted ({why})"
                                                             for name, why in sorted(unreliable.items())]
                   for host in passed}
        reference, reference_doubt = None, f"the reference host {grades.REFERENCE} was not run"
        if grades.REFERENCE in measured:
            reference_doubt = None
            if decision.missing(measured[grades.REFERENCE]) or decision.doubts(
                    measured[grades.REFERENCE], doubted[grades.REFERENCE],
                    can_fail.get((grades.REFERENCE, skill), {})):
                reference_doubt = f"the reference host {grades.REFERENCE}'s result is not settled"
            else:
                reference = measured[grades.REFERENCE]
        found["skills"][skill] = {}
        for host in sorted(record["hosts"]):
            entry = {"model": record["hosts"][host]["model"],
                     "host_version": record["hosts"][host]["version"]["version"]}
            if host not in measured:
                entry.update(label="incomplete", gaps=[f"not run: {why}" for why in not_run.get(host, ["no probe"])])
            else:
                other = host != grades.REFERENCE
                entry.update(measured[host], **rest.get((host, skill), {}),
                             trigger=triggers.label(own, scored.get((host, skill), {}),
                                                    unsettled.get((host, skill, "trigger"), []),
                                                    inferred.get((host, skill), 0), decision.THRESHOLDS),
                             false_done={arm: measures.share(tally["false_done"], tally["decided"], **tally)
                                         for arm, tally in sorted(false_done.get((host, skill), {}).items())},
                             pass_rate_by_source=_sources(by_source.get((host, skill), {})),
                             **decision.decide({**measured[host], **rest.get((host, skill), {})}, doubted[host],
                                               reference if other else None,
                                               reference_doubt if other else None,
                                               false_done=can_fail.get((host, skill), {})))
            entry["remakes"] = remade.get((host, skill), [])
            entry["extra_runs"] = {f"{made['case']}, {made['arm']}": n for made, n in _added(gates, host, skill)}
            found["skills"][skill][host] = entry
    found["shipped"] = {skill: shipped(hosts, grades.REFERENCE) for skill, hosts in found["skills"].items()}
    found["agreement"] = agreement.questions(folder, attempt, gates["grade"]["outcome"]["runs"],
                                             gates["run"]["outcome"])  # changes no label
    found["no_reason"] = endings.unrecorded(folder / "attempts", attempt)  # changes no label
    return found


def _unknown(scored, by_case, by_source, made, record, case):
    """Count the task run `made` of `case`, still unscored after its remake, as a run of unknown outcome (doc 12,
    Remakes): None in `scored` and, where the case asks a rule question, in its rule outcomes, which the rates, lift
    and headroom set by the arm's move and the doubts name (`verdicts.summary`); and `unknown` in its case and arm's
    false-done tally, a false done at the skill's worst (`decision`)."""
    slot = (made["host"], made["skill"])
    scored.setdefault(slot, {}).setdefault((made["case"], made["arm"]), []).append(None)
    if verdicts.asks_rule(case) and not arms.skill_only(record, made["skill"], made["case"]):
        by_source.setdefault(slot, {}).setdefault(made["arm"], {}).setdefault("rule", {}).setdefault(
            made["case"], []).append(None)
    tally = by_case.setdefault(slot, {}).setdefault((made["case"], made["arm"]),
                                                    {"false_done": 0, "decided": 0, "undecided": 0})
    tally["unknown"] = tally.get("unknown", 0) + 1


def _rules(per_arm):
    """{(case id, arm): [rule outcome]} of `per_arm` ({arm: {source: {case id: [outcome]}}}): each scored run's
    outcome counting its rule expectations only, the one input lift and headroom read (`verdicts.summary`)."""
    return {(i, arm): found for arm, sources in per_arm.items() for i, found in sources.get("rule", {}).items()}


def _sources(per_arm):
    """{arm: {source: {"rate", "runs"}}}: each arm's pass rate counting one source's expectations only, the mean of
    per-case rates as the pass rate is (`rates.mean`), and the scored runs it rests on. Reported, never decided."""
    known = {arm: {source: kept for source, cases in sources.items()
                   if (kept := {i: [o for o in found if o is not None] for i, found in cases.items()})
                   and any(kept.values())} for arm, sources in per_arm.items()}  # an unknown run skipped
    return {arm: {source: {"rate": rates._round(rates.mean({i: [[int(o), 1] for o in found]
                                                               for i, found in cases.items() if found})),
                           "runs": sum(map(len, cases.values()))}
                  for source, cases in sorted(sources.items())}
            for arm, sources in sorted(known.items()) if sources}


def shipped(hosts, reference):
    """Whether the round lists the skill as shipped (doc 12, Proven use): on the reference host, its task label is
    `verified` and its trigger label (`triggers.label`) is met. Either alone is not enough."""
    entry = hosts.get(reference, {})
    return entry.get("label") == "verified" and (entry.get("trigger") or {}).get("met") is True


def with_extras(gates):
    """`gates` with the runs of every pass of the extra runs gate added to the run gate's, and the grades and the
    goldens each pass found untrusted to the grade gate's: the one list of runs and grades that every count, doubt
    and regrade (`regrade.pages`) reads."""
    passes = gates.get("extra runs", {}).get("outcome", {}).get("passes", [])
    if not passes:
        return gates
    trust = {name: dict(questions) for name, questions in gates["grade"]["outcome"]["goldens"].items()}
    for found in passes:
        for name, questions in found["goldens"].items():
            for question, why in questions.items():
                trust.setdefault(name, {})[question] = trust.get(name, {}).get(question) or why
    made = gates["run"]["outcome"] + [m for found in passes for m in found["runs"]]
    return {**gates, "run": {**gates["run"], "outcome": made},
            "grade": {**gates["grade"], "outcome": {**gates["grade"]["outcome"], "goldens": trust, "runs": gates[
                "grade"]["outcome"]["runs"] + [graded for found in passes for graded in found["grades"]]}}}


def _added(gates, host, skill):
    """[(a run, the extra runs of its case and arm)] for each case and arm of `skill` on `host` the extra runs gate
    extended, one run standing for each."""
    added = {}
    for found in gates.get("extra runs", {}).get("outcome", {}).get("passes", []):
        for made in found["runs"]:
            if (made["host"], made["skill"]) == (host, skill):
                added.setdefault((made["case"], made["arm"]), [made, 0])[1] += 1
    return [tuple(pair) for _, pair in sorted(added.items())]


def _tally(per_case, keep):
    """{arm: false-done tally} summed over the cases of `per_case` ({(case id, arm): tally}) that `keep` keeps."""
    found = {}
    for (case_id, arm), tally in sorted(per_case.items()):
        if keep(case_id):
            total = found.setdefault(arm, {"false_done": 0, "decided": 0, "undecided": 0})
            for key, count in tally.items():
                total[key] = total.get(key, 0) + count
    return found


class LabelError(Exception):
    """The store does not hold what a label is computed from."""


def label_gate(r):
    """The label gate of the round `r` (`gates.Round`): the attempt's label file, written to the store."""
    found = labels(r.folder, r.attempt, r.record, r.cases, prices.load(r.repo))
    path = r.folder / "labels" / f"{r.attempt}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    r.write(path, found)
    return {skill: {host: entry["label"] for host, entry in hosts.items()} for skill, hosts in found["skills"].items()}
