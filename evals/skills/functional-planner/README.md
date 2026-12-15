# Evals for functional-planner

Trigger and task evals for the functional planner, as cases of the eval harness
([11 · Evals](../../../docs/design/11-evals.md)). The skill is not written yet: these are its stage 1 cases, and
the intent behind them is in its stage report, [stage-1.md](stage-1.md).

The eleven older task cases, four plan cases and seven pressure cases, were removed to be rewritten
(`plan/planning-role/old-worlds-rewrite.md` in the project files). Each returns under its old id, on one of the
four base projects in `evals/fixtures/`, as its own pull request.

Three task cases remain. They use larger worlds, each with business pages, code and open points, written by an
author who had not seen the planner's tests:

- `plan-substitutions`: a grocery co-op's online ordering app; the request asks for a plan for substitutions.
- `plan-repair-reporting`: a letting agent's tenant and landlord portal; the request asks for a plan for online
  repair reporting.
- `plan-online-registration`: a youth soccer association's league tools; the request asks for a plan for online
  registration.

In each, the plan is asked twelve fact questions, each on a fact the business pages state, and the rule questions
S-1 and S-2 of [rule-questions.json](rule-questions.json).

`trigger-t01` to `trigger-t20` are its trigger cases: ten should trigger and ten should not, half in the test
split. Results per host will be in `evals/results/functional-planner.json`. Rounds run as
[ROUNDS.md](../../harness/ROUNDS.md) says.
