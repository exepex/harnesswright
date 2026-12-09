"""The trial of new task cases (doc 12, Trial): 3 runs without the skill, graded by two graders, with no goldens,
before the cases get their goldens. Its one output is the graders' agreement on each question.

One rule: a trial is a round whose plan says `"trial": true`, and it goes through the gates of a round that make
and grade runs, and no other. Its runs are in the without-skill arm only (`arms.of`), and its gates are the lint,
probe, run, check and grade gates of a round, then the trial gate (`gates.trial_gate`), which gives the agreement
per question (`agreement.questions`). It runs no fault gate, no extra runs and no label gate, so it has no label and
cannot be published (`results.finished`); it is kept in its own round folder, so no round reuses its runs. It runs
no kit check either: what it measures, the questions, is the kit under test, which the judges approve after it.

A trial plan (`refused`) names task cases only, each without goldens yet, of skills that are not internal, with 3
runs and no previous version, extra runs or fault case. Every question a trial asks is untrusted, as no golden
calibrates it; the graders' sheets are kept all the same, and agreement reads them. A question below the agreement
line, or one a retry flipped, is named under `rewrite`: a contract question is reworded once or dropped, and a rule
question changes only as a new version of its file.

Run from the repository root:

    python3 evals/harness/rounds.py trial PLAN.json --store DIR [--host-path PATH ...] [--seed N]

Standard library only.
"""

from pathlib import Path

from cases import SKILL_ONLY

RUNS = 3  # the runs of a trial (doc 12, Trial)


def refused(data, known_cases, kinds, repo):
    """Why the trial plan `data` cannot run, as a list of reasons (empty when it can): `known_cases` are its cases
    ({skill: {id: Case}}) and `kinds` the skills' kinds (`registry.kinds`)."""
    why = [f"a trial has no {field}" for field in ("previous", "fault_case") if field in data]
    if data.get("extra_runs", 0):
        why.append("a trial has no extra runs")
    if data["runs"] != RUNS:
        why.append(f"a trial has {RUNS} runs, not {data['runs']}")
    for skill, known in sorted(known_cases.items()):
        if kinds.get(skill) == "internal":
            why.append(f"{skill} is internal and never runs without itself")
        for case_id, case in sorted(known.items()):
            if case.kind != "task" or case.situation in SKILL_ONLY:
                why.append(f"{skill}/{case_id} is not a task case run without the skill")
            if (Path(repo) / "evals" / "goldens" / skill / case_id).exists():
                why.append(f"{skill}/{case_id} has goldens, and a trial comes before them")
    return why
