"""Hand-off cases (doc 12, Hand-offs): a case whose world holds the output file of the skill before it, sound or
faulty, which the skill under test must accept or reject.

A case says so in its `handoff` field (`cases.py`): the skill the file comes from, the file's world path, whether
it is sound, and for a faulty case its sound twin. The kit part `evals/handoffs.json` lists, for each skill, the
skills it takes files from (`registry.handoffs`). Two rules read them, each from one place:

- `problems`, the twin rule, which `rounds.plan` holds every planned skill's cases to: a hand-off case comes from a
  skill the kit lists for its skill, and its file is a file of its world. A faulty case's twin is in the round, is
  sound, comes from the same skill through the same file, has the same prompt, and has a world that differs from
  the faulty one in that file only. So the one thing a faulty case changes is the file the skill must judge.
- `uncovered`, the coverage rule, which the label reads (`verdicts.missing`): each listed pair has a sound and a
  faulty case in the round, or the label stays `incomplete`, naming the pair.

Standard library only.
"""


def problems(known, listed):
    """Every way the hand-off cases of one skill break the twin rule. `known` is {case id: Case} of the cases the
    round runs, `listed` the skill's entry of `registry.handoffs`, None when the kit does not list the skill."""
    found = []
    for case_id, case in sorted(known.items()):
        given = case.data.get("handoff")
        if not given:
            continue
        if given["from"] not in (listed or {}):
            found.append(f"{case_id}: hand-off from {given['from']}, which evals/handoffs.json does not list for "
                         f"{case.skill}")
        if not str(case.world_files.get(given["file"], "")).startswith("file "):
            found.append(f"{case_id}: hand-off file {given['file']} is not a file of its world")
        if given["sound"]:
            continue
        twin = known.get(given["twin"])
        theirs = twin.data.get("handoff") if twin else None
        if not theirs:
            found.append(f"{case_id}: its twin {given['twin']} is not a hand-off case of the round")
            continue
        if not theirs["sound"] or (theirs["from"], theirs["file"]) != (given["from"], given["file"]):
            found.append(f"{case_id}: its twin {given['twin']} must be sound, from {given['from']} through "
                         f"{given['file']}")
        if twin.data["prompt"] != case.data["prompt"]:
            found.append(f"{case_id}: its twin {given['twin']} must have the same prompt")
        mine, other = dict(case.world_files), dict(twin.world_files)
        changed = mine.pop(given["file"], None) != other.pop(given["file"], None)
        if mine != other or not changed:
            found.append(f"{case_id}: its world must differ from {given['twin']}'s in {given['file']} only")
    return found


def record(known, listed):
    """The manifest's record of one skill's hand-offs: the skills the kit lists it as taking files from (`listed`,
    None when the kit does not list the skill) and each hand-off case's source and soundness."""
    return {"listed": None if listed is None else sorted(listed),
            "cases": {i: {"from": c.data["handoff"]["from"], "sound": c.data["handoff"]["sound"]}
                      for i, c in sorted(known.items()) if c.data.get("handoff")}}


def uncovered(recorded):
    """Each listed pair the round has no sound or no faulty case of, as `<from skill> sound` or `<from skill>
    faulty`. A record with no list leaves nothing here; `verdicts.missing` names the unlisted skill instead."""
    held = {(c["from"], c["sound"]) for c in (recorded or {}).get("cases", {}).values()}
    return [f"{source} {('faulty', 'sound')[sound]}" for source in (recorded or {}).get("listed") or ()
            for sound in (True, False) if (source, sound) not in held]
