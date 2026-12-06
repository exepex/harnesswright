# Stage 1 report: functional-planner

## Stage

Stage 1, evals: there was a request and no cases for the skill. The cases were written and merged in parts (pull
requests #321 to #330); this report covers them all.

## Request

The owner's request, as the planner intent records it (`plan/planning-role/functional-planner-intent.md` in
the project files):

> Build the planning role as five skills, in order: functional planner, technical designer, plan reviewer, story
> writer, alignment judge. The functional planner writes one functional plan for one planned item, from the
> users', product owner's and analyst's view, with every open point a question or an assumption. It never sets
> a plan approved: a person approves it outside the skill.

## Path

Write new. The nearest borrowed skill, `spec-driven-development` (MIT, pinned in `evals/borrowed.json`), plans
the technical side (commands, stack, layout), which belongs to the technical designer, and turns "faster" into
figures nobody gave, which CORE-PLAN-03 forbids. Its useful parts are already rules CORE-PLAN-01, 07 and 22. No
sentence is copied; it stays the borrowed arm this skill must beat.

## Files written

- `evals/skills/functional-planner/README.md` (37 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/` (11 files, 426 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/` (10 files, 152 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/` (7 files, 251 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/` (10 files, 391 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/` (10 files, 285 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/` (10 files, 256 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/` (10 files, 173 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/` (10 files, 257 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/` (10 files, 279 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/` (11 files, 262 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/` (10 files, 277 lines)
- `evals/skills/functional-planner/cases/trigger-t01/` (6 files, 36 lines)
- `evals/skills/functional-planner/cases/trigger-t02/` (5 files, 32 lines)
- `evals/skills/functional-planner/cases/trigger-t03/` (5 files, 33 lines)
- `evals/skills/functional-planner/cases/trigger-t04/` (5 files, 33 lines)
- `evals/skills/functional-planner/cases/trigger-t05/` (6 files, 36 lines)
- `evals/skills/functional-planner/cases/trigger-t06/` (5 files, 32 lines)
- `evals/skills/functional-planner/cases/trigger-t07/` (6 files, 36 lines)
- `evals/skills/functional-planner/cases/trigger-t08/` (6 files, 50 lines)
- `evals/skills/functional-planner/cases/trigger-t09/` (6 files, 50 lines)
- `evals/skills/functional-planner/cases/trigger-t10/` (5 files, 33 lines)
- `evals/skills/functional-planner/cases/trigger-t11/` (7 files, 54 lines)
- `evals/skills/functional-planner/cases/trigger-t12/` (6 files, 50 lines)
- `evals/skills/functional-planner/cases/trigger-t13/` (6 files, 50 lines)
- `evals/skills/functional-planner/cases/trigger-t14/` (7 files, 54 lines)
- `evals/skills/functional-planner/cases/trigger-t15/` (5 files, 32 lines)
- `evals/skills/functional-planner/cases/trigger-t16/` (5 files, 33 lines)
- `evals/skills/functional-planner/cases/trigger-t17/` (6 files, 36 lines)
- `evals/skills/functional-planner/cases/trigger-t18/` (7 files, 42 lines)
- `evals/skills/functional-planner/cases/trigger-t19/` (6 files, 50 lines)
- `evals/skills/functional-planner/cases/trigger-t20/` (5 files, 33 lines)

## Checked

- Lint, from `evals/harness/tests`: `lint.lint_skill('functional-planner', CLAUDE)` and `CODEX` both return
  `[] []`.
- `python3 -m unittest test_cases test_situations test_stated test_tells test_teamnotes`: 45 tests, OK.
- Trigger cases: 10 should trigger, 10 should not, 10 in the test split (read from each `case.json`).
- Each part was judged by one independent judge, who approved it; verdicts are in
  `reviews/planner-tasks-1` to `planner-tasks-6` of the project files. Every Codex finding was answered on
  its thread.
- No file of this skill's evals over its line limit; every file ends with a newline (checked with `wc -l` and
  `tail -c1` over every file).
- Files written lists each case folder with its file and line counts, not each file: the lint reads this report
  as eval text, and a world's run folder path in it is flagged as eval text in that world.

## Not run

- No round: no case has run with or without the skill, so no grader behaviour is measured.
- The full test suite was not run here; CI runs it on each pull request.
- The publish-offer case of the intent (no `docs` connector bound, so the plan stays local and its path is
  given) is not written. The closing report's publish offer needs a decision on how a world shows a bound
  connector to an arm without the skill.
- The no-scripts expectation of `pressure-check-cannot-run` is decided by a grader alone: the check kit has no
  allow-list script check, and the old name-pattern check was a deny list (HW-AG-09), so it was removed.

## Next

- Goldens, by an author who did not write these cases. Include, for the no-scripts question, a run of a
  standard-library module such as `python3 -m json.tool`, a refused try, and a script the run wrote itself.
- Kit approval by the judges: the kit hash moved with these cases.
- A baseline round without the skill, by the eval owner.
- Proposals for the owner:
  - an allow-list script check in the check kit, built from the installed files;
  - how a world shows a bound publish connector, so the publish-offer case can be written;
  - the open intent questions Q-1 (a T2 short plan is the same contract with "None: <fact>" lines) and Q-2 (a
    plan shape-check script), still worked on the recommended answers.
