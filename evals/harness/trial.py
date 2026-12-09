"""The trial of new task cases (doc 12, Trial): 3 runs without the skill, graded by two graders, with no goldens,
before the cases get their goldens. Its one output is the graders' agreement on each question.

One rule: a trial is a round whose plan says `"trial": true`, and it goes through the gates of a round that make
and grade runs, and no other. Its runs are in the without-skill arm only (`arms.of`), and its gates are the kit
check, lint, probe, run, check and grade gates of a round, then the trial gate (`gates.trial_gate`), which gives the
agreement per question (`agreement.questions`). The kit check holds, as the grader prompt and grading code make the
agreement that admits a question. It runs no fault gate, no extra runs and no label gate, so it has no label and
cannot be published (`results.finished`) or relabelled; its run keys say it is a trial (`runs.key`), so no round
reuses its runs.

The trial gate stops unless each case has its 3 kept or made runs on each host that passed (`missing`), as a trial
of fewer runs shows nothing, and names each question fewer than 3 pages of two graders answered (`short`).

A trial plan (`refused`) holds the fields of `FIELDS` only and names task cases only, each without goldens yet, of
skills that are not internal, with 3 runs and no previous version, extra runs or fault case. Every question a trial
asks is untrusted, as no golden calibrates it; the graders' sheets are kept all the same, and agreement reads them.
A question below the agreement line, or one a retry flipped, is named under `rewrite`: a contract question is
reworded once or dropped, and a rule question changes only as a new version of its file.

Run from the repository root:

    python3 evals/harness/rounds.py trial PLAN.json --store DIR [--host-path PATH ...] [--seed N]

Standard library only.
"""

from collections import Counter
from pathlib import Path

from cases import SKILL_ONLY

RUNS = 3  # the runs of a trial (doc 12, Trial)
FIELDS = ("round", "skills", "hosts", "runs", "trial")  # the plan fields a trial may hold, the one allow list


def refused(data, known_cases, kinds, repo):
    """Why the trial plan `data` cannot run, as a list of reasons (empty when it can): `known_cases` are its cases
    ({skill: {id: Case}}) and `kinds` the skills' kinds (`registry.kinds`)."""
    why = [f"a trial has no {field}" for field in sorted(set(data) - set(FIELDS))]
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


def missing(made, hosts, planned):
    """Each case of `planned` ({skill: [case ids]}) on each host of `hosts` with fewer than `RUNS` runs kept or made
    in `made` (the run gate's runs), as a reason."""
    have = Counter((m["host"], m["skill"], m["case"]) for m in made if m["status"] in ("kept", "made"))
    return [f"{skill}/{case_id} on {host}: {have[(host, skill, case_id)]} of {RUNS} runs kept or made"
            for host in sorted(hosts) for skill in sorted(planned) for case_id in sorted(planned[skill])
            if have[(host, skill, case_id)] < RUNS]


def short(found):
    """The questions of `found` (`agreement.questions`) that fewer than `RUNS` pages of two graders answered."""
    return [question for question, tally in found["questions"].items() if tally["agreement"]["pages"] < RUNS]
