"""The load stop (doc 12, Proven use): when a round stops because its pinned runs do not load the skill.

One rule, `broken`: the round stops when more than one in `LOAD_LINE` of its pinned tries are not loaded, counted
as the pinned-load rate counts them (`runs.misses`). The run gate asks after each run, giving the pinned slots not
yet run, and once more at the end with none left. A round stops early only once it can no longer end at or under
the line even if every slot left loads on its first try, so a broken pin stops within its first few slots and an
unlucky start never stops a healthy round. A slot left that ends void or not loaded only makes the end worse, so an
early stop is never wrong.

Standard library only.
"""

LOAD_LINE = 10  # the round stops when more than one in LOAD_LINE pinned tries are not loaded


def broken(missed, tries, left=0):
    """True when `missed` tries not loaded of `tries` pinned tries made, with `left` pinned slots not yet run, can
    no longer end at or under one in `LOAD_LINE`: the best end is every slot left loading on its first try, which
    adds one try and no miss each."""
    return missed > 0 and LOAD_LINE * missed > tries + left
