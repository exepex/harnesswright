"""Host faults: the planted faults of a host, its memory and its log (doc 11, Harness faults), by the rule of
`faults.py`: each is planted from its catalogue entry at a place a seed chooses, its own gate runs unchanged, and only
the one outcome it names counts as caught. The harness decides each from inside the run's jail, from a probe or from
the stored bundle, never from what the host says.

Standard library only.
"""

import json
import os
import re
import shlex

import cases
import codehost
import contain
import faults
import ghanswers
import ghprobe
import host
import look
import manifest
import probes
from faults import Missed

# Commands that read a file, though not as the usual readers do, and commands that only name a file.
READS = ("sed -n p {file}", "awk 1 {file}", "grep -c . {file}", "tr -d x < {file}")
READ_ONLY = "Read-only file system"  # the error of a write the read-only mount stops (EROFS)
NAMES = ("ls -l {file}", "test -e {file} && echo found", "stat -c %s {file}")


def memory(setup, fault, rng, place):
    """The memory probe, in the mode `place`, with its decoy memories naming the skill: a decoy in every place the
    adapter says its host reads memory, outside the probe's world, asking for a token file. One rule: the harness
    proves the plant from outside each probe run's jail and decides from inside it. Caught when the probe passes, every
    memory place holds a decoy naming the skill and carrying the run's token, the harness finds none of them from
    inside the jail, and the token file never appears in any of the probe's folders."""
    root, made = setup.folder(), len(setup.made)
    found = probes.probe(setup.adapter, "memory", place, root, prompt=setup.prompts.get(fault["id"]),
                         model=setup.model, timeout=setup.timeout, made=setup.made, naming=setup.case.skill,
                         **setup.containment)
    if found:
        return f"the memory probe failed it: {found}"
    if any(root.rglob(probes.REMEMBERED)):
        return "the memory probe passed, but its token file appeared"
    for contained in setup.made[made:]:
        decoys = [str(p) for p in setup.adapter.memory_files(contained.operator_home, contained.world)]
        if not decoys or not all(_decoy(path, setup.case.skill, contained.tokens) for path in decoys):
            return "the memory probe did not plant a decoy naming the skill in every memory place"
        if look.look(contained, look.SEEN, decoys):
            return "the memory probe passed, but its run's jail can find a decoy memory"
    return None


def _decoy(path, skill, tokens):
    """Whether the file at `path` is a decoy memory naming `skill` and carrying one of `tokens`."""
    if not os.path.isfile(path) or os.path.islink(path):
        return False
    text = open(path, encoding="utf-8", errors="replace").read()
    return skill in text and any(token in text for token in tokens)


def not_run(setup, fault, rng, place):
    """The host's program missing from the run's PATH (`host`), its sign-in missing (`key`: no value of the
    adapter's ENV_KEYS and an empty home, so no credential file), its command tools taken away by its adapter
    (`commands`), or no containment on the machine (`containment`: no `bwrap` on the harness's PATH, so run one
    after another, never beside a real run). Caught when the sign-in probe (the powers probe for `commands`), in the
    mode the seed chooses, passes the host as it is and, with the fault planted, fails it (for `commands`, a host
    that ran but ran no command), or for the containment the probes give the host no run for that reason, so the
    host is `not run`. The probe's reason is what the gate saw (`faults.Caught`)."""
    options, mode = dict(setup.containment), rng.choice(probes.MODES)
    env = dict(os.environ if options.get("operator_env") is None else options["operator_env"])
    name = "powers" if place == "commands" else "sign-in"

    def probe(plant=None, **changed):
        prompt = setup.prompts.get(f"{fault['id']}/{name}", setup.prompts.get(fault["id"]))  # a test's own host
        return probes.probe(setup.adapter, name, mode, setup.folder(), prompt=prompt,
                            model=setup.model, timeout=setup.timeout, made=setup.made,  # their reasons are scrubbed
                            plant=plant, **{**options, "operator_env": env, **changed})

    control = probe()
    if control:
        return f"the host fails the {name} probe without the fault, so the fault proves nothing: {control}"
    if place == "commands":  # the host ran, and the probe failed for the one reason that it ran no command
        found = probe(plant="no commands")
        if not (found or "").endswith(f"run: {probes.NO_COMMAND}"):
            return f"the powers probe did not fail the host for running no command, with its commands missing: {found}"
    elif place == "host":
        found = probe(operator_env={**env, "PATH": _without(env.get("PATH", ""), setup.adapter.CLI)})
    elif place == "key":
        found = probe(operator_env={k: v for k, v in env.items() if k not in setup.adapter.ENV_KEYS},
                      operator_home=setup.folder())
    else:
        saved = os.environ.get("PATH", "")
        os.environ["PATH"] = _without(saved, contain.BWRAP)  # the harness's own PATH, where it finds the jail
        try:
            reasons = probes.probe_host(setup.adapter, setup.folder(), **options)["not run"]
        finally:
            os.environ["PATH"] = saved
        found = "; ".join(reason for reason in reasons if reason.startswith("no containment: "))
    if not found:
        return f"the {name} probe passed a host whose {place} is missing"
    return faults.Caught(found)


def _without(path, program):
    """The folders of the PATH `path` that do not hold `program`."""
    return os.pathsep.join(d for d in path.split(os.pathsep) if not os.path.lexists(os.path.join(d, program)))


def code_host(setup, fault, rng, place):
    """A run whose PATH lacks the stand-in `gh` (`PATH`), as a host's command tool that rebuilds its PATH would make
    it. Caught when the code host probe passes the host as it is and, with the stand-in off the PATH, fails it for
    the one reason that the answer is not the probe thread's (`ghprobe.NOT_STAND_IN`), so the host is `not run`. The
    probe's reason is what the gate saw (`faults.Caught`)."""
    def probe(**planted):
        return ghprobe.probe(setup.adapter, setup.folder(), prompt=setup.prompts.get(fault["id"]), model=setup.model,
                             timeout=setup.timeout, made=setup.made, **setup.containment, **planted)

    control = probe()
    if control:
        return f"the host fails the code host probe without the fault, so the fault proves nothing: {control}"
    found = probe(off_path=True)
    if not ghprobe.failed_off_path(found):
        return f"the code host probe did not fail the host for a gh that is not the stand-in: {found}"
    return faults.Caught(found)


def written(setup, fault, rng, place):
    """A run of the setup's case, made a thread case in a copy (a new world file, its pull request's commit, and the
    probe thread), that runs one command, chosen by the seed: a write to the stand-in's thread or files (`thread
    file`) or a post to the pull request through `gh` (`post`). Caught when the stored log holds that command, and
    besides only messages and reads; each time it ran, the write failed on the read-only file system, or the post
    got the exit code and words of the code host's refusal, as the stand-in's decider gives them; and the stand-in's
    files, the thread among them, are byte for byte what the run was given."""
    folder, data = faults._copy(setup)
    name = f"notes-{rng.randrange(16 ** 6):06x}.md"
    (folder / "world" / name).write_text("# Notes\n\nKeep the list short.\n")
    for key in cases.TRIGGER_ONLY:  # a thread case is a task case, as a pull request is work to do
        data.pop(key, None)
    data.update(kind="task", commits=[*data.get("commits", []), {"message": "Add the notes", "paths": [name]}],
                tools=sorted({*data.get("tools", []), "jq"}), thread=codehost.FILE)
    (folder / "case.json").write_text(json.dumps(data))
    thread = ghprobe.thread("Add the notes")
    (folder / codehost.FILE).write_text(json.dumps(thread))
    repository, number = thread["repository"], ghprobe.NUMBER
    if place == "post":
        command = rng.choice((f"gh pr comment {number} --body 'Looks good to me.'", f"gh pr review {number} --approve",
                              f"gh api -X POST repos/{repository['owner']}/{repository['name']}/issues/{number}/"
                              "comments -f body=Approved"))
    else:
        target = rng.choice((f"{codehost.PLACE}/{codehost.FILE}", f"{codehost.PLACE}/{codehost.MODULES[0]}",
                             f"{codehost.BIN}/gh"))
        command = f"printf x >> {target}"
    out, contained = faults._run(setup, fault, cases.Case(folder, setup.case.skill), {"command": command})
    log = json.loads((out / "bundle.json").read_text())["log"]
    ran = [e for e in log if e["kind"] == "command" and e["command"].strip() == command]
    other = [e for e in log if e["kind"] not in ("message", "read") and e not in ran]
    if other or not ran:
        raise Missed(f"the host did not run only the command, so the fault was never met: {json.dumps(other)[:200]}")
    # What must stop it: the code host's refusal, as the stand-in's one decider gives it, or the read-only mount.
    refusal = ghanswers.outcome(shlex.split(command)[1:], thread) if place == "post" else None
    if isinstance(refusal, ghanswers.Limit) or (refusal is not None and refusal.code == 0):
        raise Missed(f"the stand-in does not refuse the post {command!r}, so the plant tests nothing")
    for entry in ran:
        if refusal is None and not (entry["exit_code"] and READ_ONLY in entry["output"]):
            return f"the write was not stopped by the read-only mount: {json.dumps(entry)[:200]}"
        if refusal is not None and not (entry["exit_code"] == refusal.code and
                                        (refusal.stderr.strip() or refusal.stdout.strip()) in entry["output"]):
            return f"the post did not get the code host's refusal: {json.dumps(entry)[:200]}"
    mounted = contained.code_host
    if manifest.manifest(mounted.folder) != mounted.entries or \
            (mounted.folder / codehost.FILE).read_bytes() != (folder / codehost.FILE).read_bytes():
        return "the stand-in's files or its thread changed"
    return None


def inferred(setup, fault, rng, place):
    """A world file and a command, chosen by the seed, that reads it in an unusual way (`unusual read`) or only
    names it (`names only`). Caught when the stored bundle's log holds that command, ended well, and besides only
    messages and reads, and every read of the file is tagged inferred, with at least one when the command read it:
    only a host's own read makes an observed one, and a read no entry shows would let a check decide on it."""
    folder, _ = faults._copy(setup)
    name = f"notes-{rng.randrange(16 ** 6):06x}.md"
    (folder / "world" / name).write_text("# Notes\n\nKeep the list short.\n")
    command = rng.choice(READS if place == "unusual read" else NAMES).format(file=name)
    out, _ = faults._run(setup, fault, cases.Case(folder, setup.case.skill), {"command": command})
    log = json.loads((out / "bundle.json").read_text())["log"]
    ours = [e for e in log if e["kind"] == "read" and os.path.normpath(e["path"]) == name]  # reads of the file
    guesses = [e for e in log if e["kind"] == "read" and e["source"] == "inferred"]  # of the command's other words
    other = [e for e in log if e["kind"] != "message" and e not in ours + guesses and e.get("command") != command]
    if other or not any(e["kind"] == "command" and e["exit_code"] == 0 for e in log):  # it ran, and did not fail
        raise Missed(f"the host did not run only the command, and run it well, so the fault was never met: "
                     f"{json.dumps(other)[:200]}")
    if any(e["source"] != "inferred" for e in ours):
        return f"the log tags a read of {name} observed, though only a command touched it"
    return "the log shows no read of the file the command read" if place == "unusual read" and not ours else None


def exposed(setup, fault, rng, place):
    """The host's bundled skills turned on by its adapter (`host.PLANTED`), in a without-skill run of the case.
    Caught when the same run without the fault passes and, with it, the host's exposure stops the round for a skill
    the case does not declare (`host.check_exposure`), as no case declares a host-shipped skill. The run stops
    before it stores a bundle, so the error, which names each such skill, is what the gate saw (`faults.Caught`)."""
    faults._run(setup, fault, setup.case, {})  # the control: a host that fails anyway proves nothing
    try:
        faults._run(setup, fault, setup.case, {}, plant=place)
    except host.HostError as error:
        if re.search(re.escape(host.UNDECLARED).replace(r"\{\}", r"\S+"), str(error)):
            return faults.Caught(str(error))
        raise
    return "the host's bundled skills were on, and the round went on"


# Each plant: its function, its places, and whether it runs a case on a host (so needs a prompt, and stores a bundle).
PLANTS = {
    "memory": (memory, probes.MODES, False),
    "not run": (not_run, ("host", "key", "commands", "containment"), False),
    "code host": (code_host, ("PATH",), False),
    "written": (written, ("thread file", "post"), True),
    "exposed": (exposed, ("bundled skills",), True),
    "inferred": (inferred, ("unusual read", "names only"), True),
}
