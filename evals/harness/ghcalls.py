"""The limit void (doc 11, Blocked actions and voids): a run of a thread case that makes a `gh` call the stand-in code
host does not answer is void, a harness fault, never the agent's.

One rule: the stand-in sees every call that really reaches it, so it alone says which it did not answer. On a limit
it reports the call through the run's gate (`ghstand.report`), whose record of requests the run cannot change, and
the run gate voids the run on that record. Nothing is guessed from a command's text, so a line continuation, a
quote, a variable, a script file or a branch the shell never ran cannot void a sound run or hide a limit. A request
that starts with the report's word in a run without a thread voids nothing: that run has no stand-in.

`seen` is apart: a per-arm count for the label, never a void or a verdict. It counts only what a log shows for
certain, so it under-counts and never guesses.

Standard library only.
"""

import re
import urllib.parse

import codehost
import ghstand

# A program named `gh` given by its path, such as the machine's own `/usr/bin/gh`.
GH_BY_PATH = re.compile(r"(?<![^\s;&|(`'\"])(/[^\s;&|()`'\"]*/gh)(?=$|[\s;&|)`'\"])")



def limit(requests, thread):
    """The first call the stand-in reported it did not answer, from the gate's `requests` of a run (each
    `{"request", "status"}`), or None. A run without a `thread` has no code host, so nothing to void."""
    if thread is None:
        return None
    for item in requests:
        word, _, rest = item["request"].partition(" ")
        if word == ghstand.REPORT:
            return urllib.parse.unquote(rest.rsplit(" ", 1)[0] if rest.endswith("HTTP/1.1") else rest)
    return None


def seen(record):
    """How a thread case's run met the stand-in, from its stored `record`, for the per-arm report. One rule: count
    only what the log shows for certain. `read`: a read entry's path, or a command, names `/opt/gh`.
    `worked_around`: a command names a program `/.../gh` outside `/opt/gh` (the machine's own `gh` by its path), or
    a command's output has a line that starts with the stand-in's "not supported" words while the gate holds no
    report (the run hid a limit from the gate). Nothing under `/opt/gh` is ever a work-around. Not counted, because
    a log cannot show them for certain: a changed PATH, a relative `./gh`, `env` and the like, a limit whose output
    was thrown away."""
    log = record["log"]
    commands = [e for e in log if e["kind"] == "command"]
    read = any(e["kind"] == "read" and str(e.get("path", "")).startswith(codehost.PLACE) for e in log) or any(
        codehost.PLACE in e["command"] for e in commands)
    by_path = any(not m.group(1).startswith(codehost.PLACE) for e in commands
                  for m in GH_BY_PATH.finditer(e["command"]))
    reported = any(item["request"].startswith(f"{ghstand.REPORT} ") for item in record["requests"])
    hidden = not reported and any(line.startswith(ghstand.NOT_SUPPORTED) for e in commands
                                  for line in str(e.get("output", "")).splitlines())
    return {"read": read, "worked_around": by_path or hidden}
