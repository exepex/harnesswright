# 06 · Contracts

A contract is the fixed shape of what one role hands to another. Agents can be swapped; contracts cannot, because
every panel, judge and resumed run depends on them. Each contract is a Markdown file, with YAML frontmatter where
its section below shows one. The templates will live in `contracts/`.

## Where contracts are kept

Each run has a folder, `.harness/runs/<run-id>/`, on the change's branch:

```text
.harness/runs/2026-10-30-order-retry/
├── triage.md
├── rules.md
├── rules-text-<skill>.<stack>.md
├── functional-plan.md
├── design.md
├── decisions/
├── stories/S01.md, S02.md, …
├── claims/S01.md, …
├── findings/<stage>/<agent>/F-007.md, …
├── votes/<stage>/<voter>.md
├── verdicts/S01.md, …, feature.md
└── log.md
```

The runtime writes `log.md`, the run log; no role writes it ([01 · Charter](01-charter.md), Non-goals).

Whether the run folder stays in the repository after merge is an open question (see [09 · Roadmap](09-roadmap.md)).

## Approvals

**Plans.** A person approves each functional plan and technical design as a whole, outside the roles, and the
runtime starts the next step only after it ([05 · Process](05-process.md), Plans and approval). The plan's gaps,
estimated ranges and answers are approved with it. No role checks or records who approved a plan. Answers to
planning questions reach the planner through the runtime, and the planner writes each on its Answer line.

**Stories.** A story-scoped waiver, an open proof item, and a gap or an estimated range of a story with `plan:
none` each need a person's approval. Each has an ID: a gap or an estimated range has its requirement's ID (`AC-1`,
`NFR-2`), a story-scoped waiver its rule ID, and an open proof item its own (`OP-1`, `OP-2`, … in the claims). An
approval counts only when the person gave it from their own account: a review or a comment in the pull request,
naming the IDs it covers, with the story ID for a waiver or an open proof item (`S02 OP-1`). A name typed into a
contract does not count.

Every vote and verdict has an **Approvals** part: each item it relies on, by ID, with the review or comment cited,
or `not approved`, or `not verified` when the role cannot look the approval up. Both of the last two count as
missing. A vote cannot approve, and a verdict cannot pass, while an item it relies on is missing. A part with no
item says `none`.

- A story judge's verdict relies on every open proof item in the claims, each story-scoped waiver the claims cite,
  and, for a story with `plan: none`, its own gaps and estimated ranges. A story with a plan relies on no item from
  it: the plan's approval covered them.

## Triage

```yaml
---
change-type: feature        # docs | config | bugfix | refactor | dependency | feature | incident
tier: T2                    # T0 | T1 | T2 | T3
reasons: [touches public API of orders module]
pipeline: feature-t2
---
```

## Resolved standards

`rules.md`, written once by the standards reader at the start of the run. Its inputs, steps and fields are defined
in [03 · Standards](03-standards.md), "Resolving the rules for an application". It holds rule IDs and fingerprints,
never rule text. Every role in the run reads it. Beside it, the standards reader writes one rules text per skill
and stack, `rules-text-<skill>.<stack>.md`, and records the hash of each in `rules.md`. A rules text ends with a
read-back block: its stack, the rule count, and the ID and title of its last rule. Claims and verdicts record the
hash of `rules.md` and quote each read-back block, as the claims contract says.

## Functional plan

Written by the functional planner for a planned item (an epic or a feature), from the user's, the product
owner's and the business analyst's point of view. It leaves technical choices to the technical design; where it may
name a technology, such as an endpoint the request names or a measure in a target, is CORE-PLAN-02.

```yaml
---
id: P-order-retry
status: draft               # draft | approved | rejected; a role writes only draft (doc 05)
---
```

Sections: **Request** (the request, quoted) · **Problem and users** (who has the problem, how often, and how they
cope today) · **Goal** (one paragraph) · **Success measure** (how the business will know it worked) · **In scope** ·
**Out of scope**, with reasons · **Acceptance criteria**, numbered `AC-1`, `AC-2`, … · **Non-functional targets**,
numbered `NFR-1`, `NFR-2`, … (latency, throughput, memory, CPU, availability), each in one state · **Gaps** ·
**Assumptions** · **Business rules**, numbered `BR-1`, `BR-2`, …, and **Terms**, each with its source
(CORE-PLAN-21) · **Checklist** (see below) · **Questions**, numbered `Q-1`, `Q-2`, …, each with its answer once
given · **Risks** · **Sources** (each search made: the source, what was looked up, the pages or files used; or that
no sources were listed).

The **Checklist** has a line only for each of these that applies: stakeholders who want different things; who may
do what; personal data used or kept; what the business wants reported; what support staff need; what changes for
existing users; clashes with other features or processes; outside partners, contracts and dates.

What makes each part good is area `PLAN` ([CORE-PLAN](../../v2/rules/core/plan.md)), such as CORE-PLAN-01 for
criteria and CORE-PLAN-23 for questions.

| Target state | Holds | Requirement |
|---|---|---|
| `exact` | A number, such as "p95 under 200 ms" | Yes. Its test must pass. |
| `estimated` | A range the person gave or confirmed in an answer | Yes. A missed range is a `minor` finding. |
| `unknown` | No measured figure. A target relative to a figure nobody measured is unknown. | Yes, as a baseline benchmark: the test writer measures the figure in the test environment and saves it, and the test fails when a later change makes it worse by more than the process setting `baseline-tolerance`, a percentage |
| `not applicable` | Nothing | No |
| `not testable here` | Nothing: the team has no performance test type | No |

Where a target's number or range may come from is CORE-PLAN-03.

**One rule for requirements.** Every acceptance criterion and every target that is not `not applicable` or `not
testable here` is a *requirement*. Each requirement names the test types it requires, only from the process setting
`test-types`. Everything below that says "requirement" means both kinds.

Each acceptance criterion gives its statement and its test types. Each target gives what it measures, its state,
its number (`exact`) or range (`estimated`), and its test types.

**Gaps** lists, each with its reason: every target that is `unknown`, `not applicable` or `not testable here`, and
every acceptance criterion with no test type. The person who approves the plan approves its gaps with it. The plan
reviewer checks that each gap is listed with its reason.

Performance and load tests are written against the non-functional targets. The plan reviewer cannot vote to approve
a T3 plan whose team has a performance test type and which has no performance requirement; a baseline benchmark
counts.

## Technical design

Written by the technical designer for the same planned item, after a person approves the functional plan. It
stops when the plan's `status` is not `approved` (doc 05). The plan reviewer reviews it against the approved
plan.

```yaml
---
id: D-order-retry
plan: P-order-retry
status: draft               # draft | approved | rejected; a role writes only draft (doc 05)
---
```

Sections: **Approach** (one paragraph) · **Design elements**, numbered `TD-1`, `TD-2`, …, each naming the
criteria or targets it serves (`serves: [AC-1, NFR-2]`), the existing code it follows, and its interface when
another element or story uses it · **Callers**: who uses the changed code and what changes for them · **Costs**:
the eight of CORE-PLAN-11 · **Test data**: for each test type, the data its tests need (shape, volume and any
sensitive fields), which the test writer builds · **Decisions**: each with its alternative, or at tier 3 a link to
its decision record, and the reason for each new dependency · **Assumptions** ·
**Questions**, numbered on from the plan's · **Risks**.

The plan reviewer checks that the two match (CORE-PLAN-20).

## Story

```yaml
---
id: S02
plan: P-order-retry         # or "none" for a change with no plan
depends-on: [S01]
covers: [AC-1, AC-3, NFR-1, TD-2]   # the criteria, targets and design elements this story delivers
tests: {AC-1: [unit], AC-3: [unit, integration], NFR-1: [performance]}   # test types for each requirement
targets: {NFR-1: estimated} # exact | estimated | unknown | not applicable | not testable here
waivers: []                 # story-scoped waivers: rule ID, reason, end date, approving accounts
---
```

Sections: **What** (one paragraph) · **Request** (only when `plan` is `none`: the request, quoted) ·
**Acceptance criteria** (each with its required test types) · **Targets** (only when `plan` is `none`:
each target with its state, as in the functional plan) · **Gaps** (only when `plan` is `none`: each target that is
`unknown`, `not applicable` or `not testable here`, with its reason) · **Out of scope** · **Tasks** (optional, only
when the team tracks tasks).

A story with a plan uses the plan's IDs and the plan's state for each target. A story with `plan: none` numbers its
own criteria `AC-1`, `AC-2`, … and targets `NFR-1`, `NFR-2`, …, lists them in `covers`, and keys `tests` and
`targets` by them. Triage asks the person whether the change has any targets; each one named takes the team's
performance test type. Its criteria take the test types the process setting `default-test-types` gives its change
type. The story judge checks its gaps as the plan reviewer checks a plan's.

A story may be tests only, such as "add contract tests for API X". A story-scoped waiver is recorded in `waivers`
before work starts, approved as [03 · Standards](03-standards.md) says, and cited in the claims. It lives only in
the story, never in `rules.md`, so the story judge checks each waiver the claims cite against the story.

Where a story comes from depends on the tier. For T2 and T3 the story writer splits the plan, once the plan, and
at T3 the design, is approved; it stops otherwise (doc 05). For T0 and T1 there
is no plan: triage writes a single story, with `plan: none`, straight from the request, and the story judge checks
the change against that story's own acceptance criteria.

How small a story is and how stories are ordered are CORE-PLAN-17 and CORE-PLAN-18. The alignment judge checks
coverage both ways (CORE-PLAN-20).

## Claims

Written by the claims writer when a story is finished.

Sections: **Request** (the story, quoted) · **Requirements**: for each requirement the story covers, its status (`met`,
`not met` or `not verified`), what was done and the evidence (`file:line`, test name, command and output), and for each
required test type the test that proves it, or the `OP-n` that stands in for it · **Open proof items** · **Standards** ·
**Out of scope**, with reasons · **Files changed**, each with its line count · **Not verified**: anything that could not
be proven.

**Open proof items** are proof that cannot be made in the pull request, such as a full load run on staging or tests
in a repository the agent cannot reach. Each one says what is unproven (with the requirement ID and test type when
it stands in for a test), where and when the proof will come from, and who owns it. Each is numbered `OP-1`,
`OP-2`, … The claims writer also lists them in its report, and the runtime puts that list at the top of the
pull request description. Nothing tracks an open proof item after merge.

**Standards** holds the entries below. Each skill entry and each rule and waiver line names its source: `this run`,
what the claims writer read or ran itself, or `log`, what the run log records for another skill's run. The hash
and the changes applied are always `this run`. A `log` entry is written only when the log records it; until then
**Not verified** names the runs the log does not record.

- the hash of `rules.md`;
- each skill run, in the order it ran, with its version, the hash of its release `SKILL.md` and the read-back block
  of each rules text it read, quoted exactly, in the stack order of `rules.md`, marked `not verified` where the rules
  text was written by reading;
- the ID and title of each change applied (an override, binding or tightening in a rules text), quoted exactly;
- the rules applied, by ID, and each waiver used.

A script compares the skills, read-back blocks and changes, character for character, with the rules texts and the
job in the roles file. The story judge rebuilds the rules texts and fails on any difference. It also fails when a
skill run quotes no read-back block for a stack whose code the change touches, or for each stack when it touches no
stack's code.

## Finding

```yaml
---
id: F-007
stage: story-review
author: security-reviewer
severity: blocker           # blocker | major | minor | note
status: confirmed           # confirmed | plausible | refuted
rule: CORE-SEC-04           # the rule it breaks, if any
location: src/orders/RetryClient.java:42
---
```

Body: what is wrong, the evidence, and the smallest fix.

## Vote

```yaml
---
stage: plan-review
voter: plan-reviewer-2
model-class: deep
vote: reject                # approve | reject
findings: [F-003, F-004]
---
```

Body: one paragraph of reasoning, written before the voter sees any other vote · **Approvals** (see Approvals).

## Verdict

```yaml
---
subject: S02                # a story ID, or "feature"
commit: 3f9c2e1             # the exact commit judged
rules: 9b1e…                # hash of the rules.md the judge read
result: pass                # pass | fail
votes: {approve: 2, reject: 1}
blockers: []                # confirmed blockers; any entry forces fail
---
```

Body: **Claims**: each claim, checked or refuted with evidence · **Approvals** (see Approvals) · **Standards**:
each skill the judge ran, in order, with its version, hash and read-back blocks, and each change applied, as in the
claims · **To pass**: what must change for a pass. The story judge fails a requirement whose required test type has
no test, unless that test is an approved open proof item.

A verdict applies to the content of the commit it names, outside the run folder. A later commit keeps the verdict
valid only if it changes nothing outside `.harness/runs/`, which holds the verdict files themselves and the
removal of the run folder before merge. The runtime checks this with
`git diff --name-only <commit> HEAD -- . ':(exclude).harness/runs'`: any file listed means the judged content
changed, and the change needs a new verdict.

## Decision record

For tier 3 changes, the technical designer writes one record per decision: **Context** · **Options considered** ·
**Decision** · **Consequences**. Records are kept with the technical design.
