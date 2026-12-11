# 10 · Skills: sourcing, design and portability

Every skill in harnesswright is designed by the skill designer, sourced borrow-first, written to run the same way
on every supported agent host, and proven by evals before release.

## Borrow first

Before a skill is written, the skill designer searches what already exists: skills published by Anthropic,
OpenAI, Google, Microsoft and GitHub, security firms such as Trail of Bits, and community libraries. Each skill
then takes one of three paths:

| Path | When | What we do |
|---|---|---|
| **Adopt** | An existing skill already meets the quality checklist below | Copy it unchanged, record its source |
| **Adapt** | A good skill has gaps, host-specific parts or a different voice | Copy it, improve it, record the source and what changed |
| **Write new** | Nothing good exists | Write our own |

Licences decide what may be copied (see [08 · Governance](08-governance.md)). A skill without a licence can
inspire ours but is never copied.

Every borrowed or adapted skill carries its provenance in `metadata` frontmatter, which the Agent Skills format
allows:

```yaml
metadata:
  source: anthropics/skills@<commit> skills/skill-creator
  source-licence: Apache-2.0
  sourcing: adapted       # adopted | adapted | new
```

`THIRD_PARTY.md` lists every source, and adapted skills keep the original licence notice where it requires that.

## The quality checklist

A skill is production grade only when it has all of these:

1. **Purpose and limits:** what the skill does, and what it does not do.
2. **Triggers:** a `description` that says what the skill does and when to use it, with concrete phrases and file
   types, plus cases where it must not trigger.
3. **Inputs:** what the skill needs, and what to do when an input is missing.
4. **Steps:** numbered and specific, each one checkable.
5. **Standards by tag:** the rules it applies are cited only as rule tags, `{{rule:<ID>}}`, on one-line `Rules:`
   lines, never repeated (CORE-TEMPLATE-05). The build fails any other citation.
6. **Verification:** how the agent proves it did the task: a command, a test, a check.
7. **Failure handling:** what to do when a step fails, and when to stop and ask one clear question.
8. **Output:** written in the matching contract from [06 · Contracts](06-contracts.md).
9. **Examples:** at least one good and one bad example.
10. **Evals:** trigger evals (should and should not trigger) and task evals (the result is right).
11. **Portability:** passes the portability rules and the portability evals below.
12. **Size:** the template `SKILL.tmpl.md` under 500 lines, detail in `references/`; the generated release skill
    within its ceilings (CORE-TEMPLATE-02).

## Portability

The same skills must work with every frontier model, through any agent host that reads the Agent Skills
standard, with the same behaviour. A skill runs inside a host, such as Claude Code, OpenAI Codex or Gemini CLI,
which runs the model, or inside a system that calls a model API. So harnesswright targets the standard, not a list
of models or hosts, and a new model or host is supported by adding one adapter, never by changing a skill.

### What can and cannot be promised

The **text, scripts and contracts** of a skill can be identical everywhere, and they will be. The **behaviour**
cannot be guaranteed identical. Different models follow the same instructions with different skill, and different
hosts load and trigger skills in different ways. So harnesswright does three things instead of promising zero
variance:

1. It writes skills so that as little as possible depends on the model or host (the rules below).
2. It measures the behaviour on every supported host with the same evals.
3. It releases a skill as portable only when every verified host passes within a set tolerance of the reference
   host.

No one can test every model that exists or will exist, so each host and model pairing carries one of these labels
for each skill:

| Label | Meaning |
|---|---|
| **Verified** | The skill's evals were run on this host and model and met the thresholds below |
| **Compatible** | The host reads the Agent Skills standard, but the evals have not been run on it yet |
| **Unsupported** | The evals were run and did not meet the thresholds; the gap is recorded |
| **Too close** | The evals were run, but a measure or floor stayed too close to its line after the extra runs |
| **Inconclusive** | The evals were run, but too few times to decide, or a team skill showed no lift over the baseline |
| **Incomplete** | A result is missing, or the model that produced the results is not known |

Every result records what produced it: the harnesswright commit, the host version, the model the host used, the
host's permissions, and hashes of the skill and the eval files. Each host runs tasks with the same powers: it may run
commands and write inside the task's workspace, and reaches only its model hosts, through the gate
([11 · Evals](11-evals.md)).

Skills are of two kinds. A `team` skill ships in the release zip and is used by teams; it is measured in a team
repository by its lift over a plain agent. An `internal` skill, such as the skill designer, only builds
harnesswright; it is measured in a copy of the harnesswright layout by its reliability and by its output passing
harnesswright's own checks. A `verified` label means that for its kind. [12 · Verdicts](12-verdicts.md) gives both.

The labels for every skill are kept in `evals/results/` and updated whenever evals run. How evals are built and run is set in [11 Evals](11-evals.md), and how they are scored in [13 Scoring](13-scoring.md).

### Portability rules

These are rules of harnesswright itself, for writing harness skills, like the `HW-AG` rules in `AGENTS.md`. They
are not layered standards: they do not use the rule format of [03 · Standards](03-standards.md), no layer of a
consuming repository can override or loosen them, and they change only through a change to this document.

| ID | Rule |
|---|---|
| `HW-PORT-01` | Frontmatter uses only fields from the Agent Skills specification: `name` (matching the folder name), `description`, and optionally `license`, `compatibility` and `metadata` (string values only). The experimental `allowed-tools` field is not used, because hosts treat it differently. Host-specific fields live in adapters. |
| `HW-PORT-02` | The body names no host tool (such as a host's sub-agent, skill or patch tool). It uses plain verbs: "run the command", "read the file", "start an independent reviewer". |
| `HW-PORT-03` | A step that needs a host feature names the capability. Where the step needs no independence, such as parallel work, the skill gives a fallback that works in a single agent, in sequence. Where it needs independence (a reviewer, judge, verifier or panel voter), there is no in-session fallback: the step runs in a fresh, separate agent that receives only the contracts and the change, as [04 · Roles](04-roles.md) requires. If the host cannot start one, the runtime stops and escalates to the human. No one, the owner included, can waive this independence. |
| `HW-PORT-04` | Logic that must give the same result everywhere goes in a script, not in prose. Scripts use Python 3 with only the standard library, or POSIX `sh`, make no network calls and are deterministic. |
| `HW-PORT-05` | The repository's `AGENTS.md` lists every skill with its path and trigger, so a host that does not load skills automatically can still find and read them. |
| `HW-PORT-06` | Outputs follow the contracts, so results from different hosts can be compared field by field. |
| `HW-PORT-07` | Instructions are explicit. Nothing relies on a habit of one model, such as guessing an unstated output format. |
| `HW-PORT-08` | Every step that runs a bundled script has a no-script fallback. When the repository profile says `scripts: forbidden` ([07 · Repository profile](07-repo-profile.md)), or the script cannot run (no interpreter, the host or the person refuses it), the agent does not run it and never claims its result. It does by reading what it can, marks every result the script would have checked `not verified`, and tells the person first that the check did not run and that the team must do it by hand. |

### Host adapters

Anything host-specific lives in `adapters/<host>/`, never in a skill: where the host loads skills from, how roles become
that host's agent definitions, how sub-agents are started, which model each model class maps to, and how evals run.
The adapters today are Claude Code (the reference host) and OpenAI Codex. A goose adapter is planned, so that
graders of several model families can be compared through one OpenRouter route. harnesswright picks no runtime: any host
or system can use the skills, and a host is added one adapter at a time, with the same evals, when the owner asks.

### Portability evals

Each skill's evals run on every supported host with the same inputs. The default thresholds, which the owner can
change, are:

| Measure | Default |
|---|---|
| Task eval pass rate on each host | At least 90% |
| Gap to the reference host | At most 10 percentage points |
| Trigger accuracy on each host | At least 90% of should-trigger and should-not-trigger cases |
| Runs behind each result | At least 3 successful runs per trigger query, per task and per baseline task |
| Lift over the baseline | Rule-question pass rate with the skill above the rate without it (team skills only; [12 · Verdicts](12-verdicts.md#rule-questions)) |
| Headroom | Rule-question pass rate without the skill at most 70%; above it the label is at most `inconclusive`, with the reason "no headroom" (team skills only) |
| Format conformance with the skill | At least 90% of the skill's format expectations passed, one not decided counting as failed; a floor on top of the lift, never in its place |
| Each pressure situation with the skill | Every run passes; one failure is `too close` and earns extra runs ([12 · Verdicts](12-verdicts.md)); a pooled pass rate never hides one |

## The skill designer

The skill designer is the role that makes and improves every skill. Its skill starts from Anthropic's
skill-creator (Apache-2.0), which drafts skills, runs evals, benchmarks variants and tunes descriptions for
triggering. We adapt it in three ways:

1. **Our checklist and formats:** the quality checklist above, the rule IDs, the contracts and the borrow-first
   search.
2. **Portability:** skill-creator's eval scripts run the Claude Code CLI directly. The adapted runner calls a host
   adapter instead, so the same evals run on every supported host.
3. **Independent review:** a skill the designer produces is judged by a separate agent before release, like any
   other change.

The designer's process for one skill:

1. Write the purpose, limits and triggers.
2. Search existing skills and choose adopt, adapt or write new.
3. Draft the skill against the checklist.
4. Write trigger and task evals.
5. Run them on the reference host and improve the skill until they pass.
6. Run them on every supported host and fix what fails, keeping the skill host-neutral.
7. Record provenance and hand the skill, its evals and the results to a judge.
