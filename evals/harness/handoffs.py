"""Hand-off cases (doc 12, Hand-offs): a case whose world holds the output of the skill before it, sound or faulty,
which the skill under test must accept or reject.

A case says so in its `handoff` field (`cases.py`): the skill the output comes from, its world path, whether it is
sound, and for a faulty case its sound twin. The kit part `evals/handoffs.json` lists, for each skill, each skill it
takes output from, with that output's contract path in the run folder (doc 06), a file or a folder, and the script
check that holds it to its contract (`registry.handoffs`). Three rules read them, each from one place:

- `problems`, the twin rule, which `rounds.plan` holds every planned skill's cases to. A hand-off case comes from a
  skill the kit lists for its skill, and its path is the listed contract path, at the world's top or under a run
  folder, and is in its world. A faulty case's twin is in the round, is sound, and comes from the same skill through
  the same path. Everything else the run can see is the same: every `case.json` field but those of `MAY_DIFFER`
  (the prompt, history, copies, siblings, tools, allowed words and the rest), the recorded thread, and every world
  entry outside the path. Inside it, some file's content must differ; a mode alone is no fault. So the one thing a
  faulty case changes is the output the skill must judge.
- `takers`, the other way round: for each planned skill, each skill the kit lists as taking its output, with
  that pair's contract path and check. A plan is refused when a pair's check is not a check of the library with
  its arguments (`unchecked`). The check gate reads the takers from the kit as it is, a relabel's too, and decides
  each pair's check on every task run of the skill (`gates.check_one`); the label reports how many runs each
  accepts (`measures`), outside every decided measure (doc 11, Label), counting only the runs `counted` names.
- `uncovered`, the coverage rule, which the label reads (`verdicts.missing`): each listed pair has a sound and a
  faulty case in the round, or the label stays `incomplete`, naming the pair.

Standard library only.
"""

# The case.json fields a faulty case may change from its sound twin: its own hand-off entry and what the run must
# show. Every other field is something the run sees or is built from, so it must be the same, allowed words too.
MAY_DIFFER = ("handoff", "expectations")


def at(path, contract):
    """True when the world path `path` is the contract path, at the world's top or under a folder."""
    return path == contract or path.endswith("/" + contract)


def inside(files, path):
    """The world entries at `path` or under it, as a folder."""
    return {p: e for p, e in files.items() if p == path or p.startswith(path + "/")}


def contents(entries):
    """Each file's content hash, so a change of mode alone is not a change of content."""
    return {p: e.split()[1] for p, e in entries.items() if e.startswith("file ")}


def problems(known, listed):
    """Every way the hand-off cases of one skill break the twin rule. `known` is {case id: Case} of the cases the
    round runs, `listed` the skill's entry of `registry.handoffs`, None when the kit does not list the skill."""
    found = []
    for case_id, case in sorted(known.items()):
        given = case.data.get("handoff")
        if not given:
            continue
        pair = (listed or {}).get(given["from"])
        if pair is None:
            found.append(f"{case_id}: hand-off from {given['from']}, which evals/handoffs.json does not list for "
                         f"{case.skill}")
        elif not at(given["file"], pair["file"]):
            found.append(f"{case_id}: hand-off path {given['file']} is not the listed contract path {pair['file']}")
        if not contents(inside(case.world_files, given["file"])):
            found.append(f"{case_id}: hand-off path {given['file']} holds no file of its world")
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
        changed = sorted(key for key in set(case.data) | set(twin.data) if key not in MAY_DIFFER
                         and case.data.get(key) != twin.data.get(key))
        changed += ["thread"] * (case.thread_data != twin.thread_data)
        if changed:
            found.append(f"{case_id}: its twin {given['twin']} must be the same in {', '.join(changed)}")
        mine, other = inside(case.world_files, given["file"]), inside(twin.world_files, given["file"])
        rest = {p: e for p, e in case.world_files.items() if p not in mine}
        if rest != {p: e for p, e in twin.world_files.items() if p not in other} or contents(mine) == contents(other):
            found.append(f"{case_id}: its world must differ from {given['twin']}'s in the content of "
                         f"{given['file']} only")
    return found


def record(known, listed):
    """The manifest's record of one skill's hand-offs: the skills the kit lists it as taking output from (`listed`,
    None when the kit does not list the skill) and each hand-off case's source and soundness."""
    return {"listed": None if listed is None else sorted(listed),
            "cases": {i: {"from": c.data["handoff"]["from"], "sound": c.data["handoff"]["sound"]}
                      for i, c in sorted(known.items()) if c.data.get("handoff")}}


def takers(offered, planned):
    """{skill of `planned`: {taker: {file, check}}}: each skill the kit (`offered`, `registry.handoffs`) lists as
    taking a planned skill's output, with that pair's entry. A skill no listed skill takes from has none."""
    found = {}
    for taker, sources in sorted(offered.items()):
        for source, pair in sorted(sources.items()):
            if source in planned:
                found.setdefault(source, {})[taker] = pair
    return found


def counted(case):
    """True for a case whose right outcome is an output the next skill takes: the one rule of which runs the
    hand-off line counts. A situation case may rightly end with no output, such as a stop, and a faulty hand-off case
    rightly rejects what it was given, so neither is counted."""
    return not case.situation and (case.data.get("handoff") or {}).get("sound", True)


def unchecked(found, library):
    """Why each pair of `found` (`takers`) cannot be decided: its check is not one of `library` with its arguments
    (`checks.validate`, the test the lint holds a case's checks to)."""
    import checks  # only when a plan is checked
    problems = []
    for source, pairs in sorted(found.items()):
        for taker, pair in sorted(pairs.items()):
            try:
                checks.validate(pair["check"]["name"], pair["check"].get("args", {}), library)
            except checks.CheckError as error:
                problems.append(f"{taker} takes {source}'s output with a check that cannot run: {error}")
    return problems


def uncovered(recorded):
    """Each listed pair the round has no sound or no faulty case of, as `<from skill> sound` or `<from skill>
    faulty`. A record with no list leaves nothing here; `verdicts.missing` names the unlisted skill instead."""
    held = {(c["from"], c["sound"]) for c in (recorded or {}).get("cases", {}).values()}
    return [f"{source} {('faulty', 'sound')[sound]}" for source in (recorded or {}).get("listed") or ()
            for sound in (True, False) if (source, sound) not in held]
