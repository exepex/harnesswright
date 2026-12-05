"""The arms of a round (doc 11, Rounds, results and labels): one table of what each arm is, which every reader takes
arms from.

One rule: no reader tests an arm by its name. Each asks the table what the arm installs, whether its task runs pin a
load, whether the baseline backstop reads its runs, and how the label compares it, so a new arm is one new row.

- `TABLE`: each arm, in order, as an `Arm`:
  - `installs`: what of the skill under test the arm installs: None (nothing), `CURRENT` (the skill at the round's
    commit) or `EARLIER` (the skill as the plan's `previous` commit holds it, `sources.previous`);
  - `pins`: True when its task runs start with the lead line that pins the skill's load (`pinned`);
  - `backstop`: True when its runs must not hold the skill's own text (`backstop.py`), as for an arm without it;
  - `compare`: how a label reads it: `BASE`, the base of the lift; `TESTED`, the arm under test; or `NOT_WORSE`, an
    arm the one under test must be at least as good as;
  - `triggers`: True when trigger cases run in it too, not task cases only;
  - `needs`: what the round must name for the arm to run: None, or `PREVIOUS_NAMED` (the plan's `previous` names
    the skill);
  - `called`: for an arm the label compares the arm under test with (`compared`), the word its measures are named
    by, as in `previous pass rate`; None for the others.
- `NAMES`: every arm's name. A grader must never learn its run's arm, so no world, prompt or page may hold one.
- `of(record, case)`: the arms a case runs in, in round `record`; `allowed(record, skill, case_id)`: every arm a run
  of that case may be keyed in.
- `pinned(record, case, arm)`: the one test of whether a run pins its skill's load (doc 12, Proven use).
- `compared(record, skill)`: the arms a skill's label compares the arm under test with, in round `record`.

Standard library only.
"""

from collections import namedtuple

from cases import SKILL_ONLY

WITHOUT, WITH, PREVIOUS = "without_skill", "with_skill", "previous_version"
CURRENT, EARLIER = "current", "earlier"  # what of the skill an arm installs
BASE, TESTED, NOT_WORSE = "base", "tested", "not_worse"  # how a label compares an arm

PREVIOUS_NAMED = "previous named"  # what an arm may need the round to name

Arm = namedtuple("Arm", "name installs pins backstop compare triggers needs called")
TABLE = (Arm(WITHOUT, None, False, True, BASE, True, None, None),
         Arm(WITH, CURRENT, True, False, TESTED, True, None, None),
         Arm(PREVIOUS, EARLIER, True, False, NOT_WORSE, False, PREVIOUS_NAMED, "previous"))
BY_NAME = {arm.name: arm for arm in TABLE}
NAMES = tuple(BY_NAME)


def skill_only(record, skill, case_id):
    """True for a case of a situation a plain agent cannot fail (`cases.SKILL_ONLY`), which runs with the skill only."""
    return record.get("situations", {}).get(skill, {}).get("cases", {}).get(case_id) in SKILL_ONLY


def internal(record, skill):
    """True for a skill the manifest records as `internal` (`rounds.plan`, from `cases.kinds`, doc 12, Skill kinds):
    it runs with the skill and its previous version only, never without itself, so it has no lift and no baseline
    backstop."""
    return record.get("kinds", {}).get(skill) == "internal"


def _arms(record, skill, case_id, task):
    """The arms of the table a run of `skill`'s case `case_id` may be in: `task` is True for a task case, False for
    a trigger case, and None when its kind is not known (every arm its skill could run then)."""
    if skill in record.get("absent", []):  # no folder yet: a baseline round runs the arms with nothing of the skill
        return tuple(arm.name for arm in TABLE if arm.installs is None)
    if skill_only(record, skill, case_id):  # a plain agent cannot fail it: the arm under test only
        return tuple(arm.name for arm in TABLE if arm.compare == TESTED)
    return tuple(arm.name for arm in TABLE
                 if not (arm.compare == BASE and internal(record, skill))  # an internal skill has no baseline
                 and (task is not False or arm.triggers)
                 and (arm.needs != PREVIOUS_NAMED or skill in record.get("previous", {})))


def of(record, case):
    """The arms `case` runs in, in round `record`: without and with the skill (with it only for an internal skill),
    and the previous version for a task case of a skill the plan gives one. Trigger cases measure the description
    that triggers the skill under test only."""
    return _arms(record, case.skill, case.id, case.kind == "task")


def allowed(record, skill, case_id):
    """Every arm a run of `skill`'s case `case_id` may be keyed in (`runs.key`), whatever the case's kind."""
    return _arms(record, skill, case_id, None)


def pinned(record, case, arm):
    """True for a task run of an arm that pins its load (`Arm.pins`) in a round whose manifest pins the load (its
    `pinned` flag): only such a run can be `not loaded`."""
    return case.kind == "task" and BY_NAME[arm].pins and record.get("pinned") is True


def ours(arm):
    """What of the skill under test `arm` installs (`Arm.installs`): None, `CURRENT` or `EARLIER`."""
    return BY_NAME[arm].installs


def compared(record, skill):
    """The arms `skill`'s label compares the arm under test with in round `record` (`verdicts.judged`): every arm a
    task case of it runs in that is neither the base of the lift nor the arm under test."""
    return tuple(name for name in _arms(record, skill, None, True) if BY_NAME[name].compare not in (BASE, TESTED))
