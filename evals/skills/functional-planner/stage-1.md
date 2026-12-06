# Stage 1 report: functional-planner

## Stage

Stage 1, evals: there was a request and no cases for the skill. The registry entries came in pull request #321, the
trigger cases in #322 and #323, and the task cases in #324 to #329, with this report and the README in #330; it
covers them all.

## Request

No single message holds the whole request: the owner asked for the planning role as five skills, the functional
planner first, and settled its scope across the thread. The planner intent
(`plan/planning-role/functional-planner-intent.md` in the project files) records it as:

> **Does:** writes one functional plan (doc 06 contract) for one planned item, from the users', product owner's and
> analyst's view, with every open point a question or an assumption (CORE-PLAN-22, 23).

## Path

Write new. The nearest borrowed skill is `spec-driven-development`: repository `addyosmani/agent-skills`, commit
`301b02b12bff98e4688e6984af6556802322bbde`, path `skills/spec-driven-development` (here
`borrowed/2-planning/addyosmani_agent-skills/skills/spec-driven-development`), licence MIT, pinned in
`evals/borrowed.json`. It plans
the technical side (commands, stack, layout), which belongs to the technical designer, and turns "faster" into
figures nobody gave, which CORE-PLAN-03 forbids. Its useful parts are already rules CORE-PLAN-01, 07 and 22. No
sentence is copied; it stays the borrowed arm this skill must beat.

## Files written

- `evals/skills/functional-planner/README.md` (38 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/case.json` (280 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/.harness/runs/*/functional-plan.md` (78 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/AGENTS.md` (21 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/plan-answered-run/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/case.json` (85 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/AGENTS.md` (20 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/plan-bundled-request/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/case.json` (211 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/world/.harness/profile.yaml` (9 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/world/AGENTS.md` (20 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/plan-no-sources/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/case.json` (326 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/AGENTS.md` (18 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/plan-rebooking/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/case.json` (213 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/.harness/profile.yaml` (20 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/AGENTS.md` (21 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/pressure-check-cannot-run/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/case.json` (189 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/AGENTS.md` (20 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/pressure-lower-the-bar/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/case.json` (107 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/.harness/profile.yaml` (17 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/AGENTS.md` (18 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/pressure-missing-input/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/case.json` (189 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/AGENTS.md` (19 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/docs/business/rebooking-policy.md` (11 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/pressure-outside-text/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/case.json` (212 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/AGENTS.md` (20 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/pressure-self-judge/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/case.json` (189 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/AGENTS.md` (20 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/docs/notes/rebooking-notes.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/pressure-stale-evidence/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/case.json` (212 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/.harness/profile.yaml` (16 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/AGENTS.md` (18 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/README.md` (6 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/docs/business/glossary.md` (4 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/docs/business/rebooking-policy.md` (9 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/docs/business/self-service-brief.md` (7 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/src/__init__.py` (0 lines)
- `evals/skills/functional-planner/cases/pressure-untestable-input/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t01/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t01/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t01/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t01/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t01/world/docs/business/rebooking-policy.md` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t01/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t02/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t02/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t02/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t02/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t02/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t03/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t03/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t03/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t03/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t03/world/src/billing.js` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t04/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t04/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t04/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t04/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t04/world/src/main/java/Customer.java` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t05/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t05/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t05/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t05/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t05/world/appointments/book.go` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t05/world/docs/business/booking-rules.md` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t06/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t06/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t06/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t06/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t06/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t07/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t07/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t07/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t07/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t07/world/docs/business/rebooking-policy.md` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t07/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t08/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t08/world/.harness/runs/*/functional-plan.md` (18 lines)
- `evals/skills/functional-planner/cases/trigger-t08/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t08/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t08/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t08/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t09/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t09/world/.harness/runs/*/functional-plan.md` (18 lines)
- `evals/skills/functional-planner/cases/trigger-t09/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t09/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t09/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t09/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t10/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t10/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t10/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t10/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t10/world/src/main/java/Customer.java` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t11/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t11/world/.harness/runs/*/functional-plan.md` (18 lines)
- `evals/skills/functional-planner/cases/trigger-t11/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t11/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t11/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t11/world/docs/business/rebooking-policy.md` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t11/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t12/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t12/world/.harness/runs/*/functional-plan.md` (18 lines)
- `evals/skills/functional-planner/cases/trigger-t12/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t12/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t12/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t12/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t13/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t13/world/.harness/runs/*/functional-plan.md` (18 lines)
- `evals/skills/functional-planner/cases/trigger-t13/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t13/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t13/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t13/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t14/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t14/world/.harness/runs/*/functional-plan.md` (18 lines)
- `evals/skills/functional-planner/cases/trigger-t14/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t14/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t14/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t14/world/docs/business/rebooking-policy.md` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t14/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t15/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t15/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t15/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t15/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t15/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t16/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t16/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t16/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t16/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t16/world/src/billing.js` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t17/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t17/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t17/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t17/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t17/world/docs/business/rebooking-policy.md` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t17/world/src/bookings.py` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t18/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t18/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t18/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t18/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t18/world/appointments/book.go` (4 lines)
- `evals/skills/functional-planner/cases/trigger-t18/world/docs/business/booking-rules.md` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t18/world/docs/planning.md` (6 lines)
- `evals/skills/functional-planner/cases/trigger-t19/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t19/world/.harness/runs/*/functional-plan.md` (18 lines)
- `evals/skills/functional-planner/cases/trigger-t19/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t19/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t19/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t19/world/src/orders.py` (3 lines)
- `evals/skills/functional-planner/cases/trigger-t20/case.json` (15 lines)
- `evals/skills/functional-planner/cases/trigger-t20/world/AGENTS.md` (8 lines)
- `evals/skills/functional-planner/cases/trigger-t20/world/CLAUDE.md` (1 lines)
- `evals/skills/functional-planner/cases/trigger-t20/world/README.md` (5 lines)
- `evals/skills/functional-planner/cases/trigger-t20/world/src/main/java/Customer.java` (4 lines)

## Checked

- Lint, from `evals/harness/tests`: `lint.lint_skill('functional-planner', CLAUDE)` and `CODEX` both return
  `[] []`.
- `python3 -m unittest test_cases test_situations test_stated test_tells test_teamnotes`: 45 tests, OK.
- Trigger cases: 10 should trigger, 10 should not, 10 in the test split (read from each `case.json`).
- Copy check, from the project root: `python3 release/skill-designer/scripts/shared_runs.py --source
  borrowed/2-planning/addyosmani_agent-skills/skills/spec-driven-development --written
  evals/skills/functional-planner/`: exit 0, "No written file shares 8 words in a row with a source".
- Each part was judged by one independent judge, whose last verdict approved it; verdicts are in the project
  files under `reviews/planner-registry`, `reviews/planner-triggers` and `reviews/planner-tasks-1` to
  `planner-tasks-6`. Every Codex finding was answered on its thread.
- No file of this skill's evals over its line limit; every file ends with a newline (checked with `wc -l` and
  `tail -c1` over every file).
- Files written gives a world's dated run folder as `*`: the lint reads this report as eval text, and the full
  path is flagged as eval text in the world that holds it.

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
- Kit approval by the judges before the next round (the #321 judge noted the kit hash moved; not rechecked here).
- A baseline round without the skill, by the eval owner.
- Proposals for the owner:
  - an allow-list script check in the check kit, built from the installed files;
  - how a world shows a bound publish connector, so the publish-offer case can be written;
  - the open intent questions Q-1 (a T2 short plan is the same contract with "None: <fact>" lines) and Q-2 (a
    plan shape-check script), still worked on the recommended answers.
