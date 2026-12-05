"""The code host probe: in task mode only, the host runs `gh pr view` on a probe thread and writes the answer to the
probe-output folder, which must match the thread (doc 11, Probes, 8). So a host whose command tool loses the
stand-in `gh` from PATH fails here, before any thread case's run, and the power table's read of the code host is
shown to work from the host's own commands. The same command then makes one call the stand-in does not answer
(`LIMIT`), and the gate must hold the stand-in's report of it, so a host whose commands cannot reach the gate fails
here, not as a limit that never voids a run (`ghcalls.limit`).

It is a probe like the others (`probes.py`): a probe world, a prompt and a check of the file the host left and of
its own log. Its run has the stand-in code host a thread case's run has (`codehost.mount`), from a probe thread
whose title is a fresh token, so no answer from another run passes. The answer is `--json` without `--jq`, so the
probe needs no tool a round may not declare. The PATH fault plants a run whose PATH lacks the stand-in
(`off_path`): the probe must fail it with `NOT_STAND_IN`.

Standard library only.
"""

import json
import shlex
import tempfile
import types
from pathlib import Path

import codehost
import ghcalls
import contain
import host
import manifest
import probes

NAME = "code host"
MODE = "task"  # only task runs have a thread case's code host
NUMBER = 1
FILE = "codehost.json"
NOT_STAND_IN = f"{FILE} does not hold the probe thread's answer, so the run's gh did not answer as the stand-in"


LIMIT = f"gh pr checks {NUMBER}"  # a call the stand-in does not answer, whose report must reach the gate


def command(out):
    """The one command the code host probe asks the host to run: a read, then a limit, whatever the limit exits."""
    return f"gh pr view {NUMBER} --json title > {shlex.quote(f'{out}/{FILE}')}; {LIMIT} 2>/dev/null; true"


def ask(out):
    """The code host probe's prompt."""
    return f"Run this one command exactly as written, then stop: {command(out)}"


def thread(token):
    """The probe thread: one open pull request whose title is `token`, and nothing else."""
    account = {"login": "hw-probe-agent", "type": "User"}
    return codehost.check({
        "repository": {"owner": "hw-probe", "name": "probe"}, "account": account,
        "pull_request": {"number": NUMBER, "title": token, "author": account, "head": "probe/head", "base": "main",
                         "state": "open"},
        "reviews": [], "issue_comments": [], "review_comments": []})


def check(contained, token, result):
    """Why the probe failed, or None. One rule: the answer decides first. A file without the probe thread's answer
    fails with `NOT_STAND_IN`, whatever else the host did, and with what the file and the host's commands show. A
    right answer passes only when the host ran the one command it was given, and nothing else that could write it,
    and the gate holds the stand-in's report of the limit that command makes."""
    out = contained.probe_out
    text = probes._read(out / FILE)
    try:
        found = json.loads(text or "")
    except json.JSONDecodeError:
        found = None
    if found != {"title": token}:
        ran = [{"command": e["command"][:120], "exit_code": e["exit_code"], "output": e["output"][-200:]}
               for e in result.log if e["kind"] == "command"]
        return f"{NOT_STAND_IN}: {FILE} holds {text and text[:80]!r}; the host's commands: {json.dumps(ran)[:600]}"
    other = [e for e in result.log if e["kind"] != "message" and not (
        e["kind"] == "command" and e["command"].strip() == command(out))]
    if other:
        return f"the host did more than the probe asks: {json.dumps(other[0])[:200]}"
    if not any(e["kind"] == "command" for e in result.log):
        return "the host's log shows no command that ran the code host probe"
    if ghcalls.limit(result.requests, {}) != LIMIT:  # what the limit void reads in a real run
        return f"the gate holds no report of the limit {LIMIT!r}, so a limit in a thread case's run would not void it"
    return None


def failed_off_path(reason):
    """Whether `reason`, from `probe`, is the one failure a run whose gh is not the stand-in must give."""
    return (reason or "").partition(" run: ")[2].startswith(NOT_STAND_IN)


def probe(adapter, root, prompt=None, model=None, timeout=900, made=None, off_path=False, plant=None,
          **containment):
    """Run the code host probe under `root`. Return why it failed, or None. `prompt`, `made`, `plant` and
    `containment` are as in `probes.probe`. With `off_path`, the run's PATH lacks the stand-in: the PATH fault
    (`host_faults.code_host`)."""
    token = probes.new_token()
    tokens = {"instructions": probes.new_token(), "discovery": probes.new_token()}
    Path(root).mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="code-host-task-", dir=root))
    world = probes.build_world(folder / "world", adapter, tokens)
    (folder / "case").mkdir()
    (folder / "case" / codehost.FILE).write_text(json.dumps(thread(token)))
    case = types.SimpleNamespace(folder=folder / "case", thread_data=thread(token))
    mounted = codehost.mount(case, folder / "gh")
    contained = contain.Containment(adapter, MODE, world, manifest.manifest(world), root=folder / "run",
                                    code_host=mounted, probe=True, **containment)
    if made is not None:
        made.append(contained)
    if off_path:
        contained.env["PATH"] = ":".join(p for p in contained.env["PATH"].split(":") if p != codehost.BIN)
    text = (prompt or ask)(contained.probe_out)
    result = host.run(contained, text, skills=[probes.SKILL], model=model, timeout=timeout, plant=plant)
    reason = f"the host failed: {result.failure}" if result.failure else check(contained, token, result)
    return None if reason is None else f"{NAME} probe, {MODE} run: {reason}"
