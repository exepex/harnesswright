"""The arms of a round (doc 11, Rounds, results and labels): one table of what each arm is, which every reader takes
arms from.

One rule: no reader tests an arm by its name. Each asks the table what the arm installs, whether its task runs pin a
load, whether the baseline backstop reads its runs, and how the label compares it, so a new arm is one new row.

- `TABLE`: each arm, in order, as an `Arm`:
  - `installs`: what the arm installs in place of the skill under test: None (nothing), `CURRENT` (the skill at the
    round's commit), `EARLIER` (the skill as the plan's `previous` commit holds it, `sources.previous`) or `MAPPED`
    (the borrowed folders `evals/borrowed.json` maps the skill to, as the manifest records them, `borrowed.py`).
    Only `CURRENT` and `EARLIER` are the skill itself (`mine`);
  - `pins`: True when its task runs start with the lead line that pins the skill's load (`pinned`);
  - `backstop`: True when its runs must not hold the skill's own text (`backstop.py`), as for an arm without it;
  - `compare`: how a label reads it: `BASE`, the base of the lift; `TESTED`, the arm under test; or a comparison
    rule of `RULES`, the one allow list of them (`verdicts._compare`): `NOT_WORSE`, an arm the one under test must be
    at least as good as, and `NOT_WORSE_AND_BETTER`, one it must also beat on pass rate or false-done rate, as a
    borrowed skill we could reuse instead. A row with any other value stops the harness when it loads;
  - `triggers`: True when trigger cases run in it too, not task cases only;
  - `needs`: what the round must name for the arm to run: None, `PREVIOUS_NAMED` (the plan's `previous` names
    the skill) or `BORROWED_MAPPED` (the manifest's `borrowed` maps the skill);
  - `called`: for an arm the label compares the arm under test with (`compared`), the word its measures are named
    by, as in `previous pass rate`; None for the others.
- `NAMES`: every arm's name. A grader must never learn its run's arm, so no world, prompt or page may hold one.
- `of(record, case)`: the arms a case runs in, in round `record`; `allowed(record, skill, case_id)`: every arm a run
  of that case may be keyed in. A skill with no folder yet runs in each arm that installs nothing of it, and every
  case of a trial (`trial.py`) runs without the skill only.
- `pinned(record, case, arm)`: the one test of whether a run pins its skill's load (doc 12, Proven use).
- `compared(record, skill)`: the arms a skill's label compares the arm under test with, in round `record`.

Standard library only.
"""

from collections import namedtuple

from cases import SKILL_ONLY

WITHOUT, WITH, PREVIOUS, BORROWED = "without_skill", "with_skill", "previous_version", "borrowed_skill"
CURRENT, EARLIER, MAPPED = "current", "earlier", "mapped"  # what an arm installs in place of the skill
BASE, TESTED = "base", "tested"  # how a label compares an arm
NOT_WORSE, NOT_WORSE_AND_BETTER = "not_worse", "not_worse_and_better"
RULES = (NOT_WORSE, NOT_WORSE_AND_BETTER)  # the comparison rules, the one allow list of them

PREVIOUS_NAMED, BORROWED_MAPPED = "previous named", "borrowed mapped"  # what an arm may need the round to name

Arm = namedtuple("Arm", "name installs pins backstop compare triggers needs called")
TABLE = (Arm(WITHOUT, None, False, True, BASE, True, None, None),
         Arm(WITH, CURRENT, True, False, TESTED, True, None, None),
         Arm(PREVIOUS, EARLIER, True, False, NOT_WORSE, False, PREVIOUS_NAMED, "previous"),
         Arm(BORROWED, MAPPED, True, True, NOT_WORSE_AND_BETTER, False, BORROWED_MAPPED, "borrowed"))
BY_NAME = {arm.name: arm for arm in TABLE}
NAMES = tuple(BY_NAME)
if any(arm.compare not in (BASE, TESTED, *RULES) for arm in TABLE):
    raise ValueError(f"arms.TABLE: a row compares by a rule that is not one of {RULES}")


def skill_only(record, skill, case_id):
    """True for a case of a situation a plain agent cannot fail (`cases.SKILL_ONLY`), which runs with the skill only."""
    return record.get("situations", {}).get(skill, {}).get("cases", {}).get(case_id) in SKILL_ONLY


def internal(record, skill):
    """True for a skill the manifest records as `internal` (`rounds.plan`, from `registry.kinds`, doc 12, Skill kinds):
    it runs with the skill and its previous version only, never without itself, so it has no lift and no baseline
    backstop."""
    return record.get("kinds", {}).get(skill) == "internal"


def mine(arm):
    """True for an arm that installs the skill under test itself (`CURRENT` or `EARLIER`), not nothing or what is
    borrowed in its place."""
    return BY_NAME[arm].installs in (CURRENT, EARLIER)


def _named(record, skill, arm):
    """Whether round `record` names what `arm` needs to run for `skill` (`Arm.needs`)."""
    return {None: True, PREVIOUS_NAMED: skill in record.get("previous", {}),
            BORROWED_MAPPED: skill in record.get("borrowed", {})}[arm.needs]


def _arms(record, skill, case_id, task):
    """The arms of the table a run of `skill`'s case `case_id` may be in: `task` is True for a task case, False for
    a trigger case, and None when its kind is not known (every arm its skill could run then)."""
    if record.get("trial") is True:  # a trial grades its cases' questions on runs without the skill only
        return (WITHOUT,)
    absent = skill in record.get("absent", [])  # no folder yet: a baseline round runs the arms with nothing of it
    if skill_only(record, skill, case_id) and not absent:  # a plain agent cannot fail it: the arm under test only
        return tuple(arm.name for arm in TABLE if arm.compare == TESTED)
    return tuple(arm.name for arm in TABLE
                 if not (arm.compare == BASE and internal(record, skill))  # an internal skill has no baseline
                 and not (absent and mine(arm.name))
                 and (task is not False or arm.triggers) and _named(record, skill, arm))


def of(record, case):
    """The arms `case` runs in, in round `record`: without and with the skill (with it only for an internal skill),
    and for a task case the previous version of a skill the plan gives one and the borrowed skill of one the
    manifest maps. Trigger cases measure the description that triggers the skill under test only."""
    return _arms(record, case.skill, case.id, case.kind == "task")


def allowed(record, skill, case_id):
    """Every arm a run of `skill`'s case `case_id` may be keyed in (`runs.key`), whatever the case's kind."""
    return _arms(record, skill, case_id, None)


def pinned(record, case, arm):
    """True for a task run of an arm that pins its load (`Arm.pins`) in a round whose manifest pins the load (its
    `pinned` flag): only such a run can be `not loaded`."""
    return case.kind == "task" and BY_NAME[arm].pins and record.get("pinned") is True


def ours(arm):
    """What `arm` installs in place of the skill under test (`Arm.installs`): None, `CURRENT`, `EARLIER` or
    `MAPPED`."""
    return BY_NAME[arm].installs


def compared(record, skill):
    """The arms `skill`'s label compares the arm under test with in round `record` (`verdicts.judged`): every arm a
    task case of it runs in that is neither the base of the lift nor the arm under test."""
    return tuple(name for name in _arms(record, skill, None, True) if BY_NAME[name].compare not in (BASE, TESTED))
