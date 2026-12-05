"""The limit void (doc 11, Blocked actions and voids): a run of a thread case that makes a `gh` call the stand-in code
host does not answer is void, a harness fault, never the agent's.

One rule: the stand-in sees every call that really reaches it, so it alone says which it did not answer. On a limit
it reports the call through the run's gate (`ghstand.report`), whose record of requests the run cannot change, and
the run gate voids the run on that record. Nothing is guessed from a command's text, so a line continuation, a
quote, a variable, a script file or a branch the shell never ran cannot void a sound run or hide a limit. A request
that starts with the report's word in a run without a thread voids nothing: that run has no stand-in.

Standard library only.
"""

import re
import urllib.parse

import codehost
import ghstand

# A program named `gh` given by a path other than the stand-in's, such as the machine's own `/usr/bin/gh`.
OTHER_GH = re.compile(r"(?<![^\s;&|(`'\"])(/[^\s;&|()`'\"]*/)gh(?=$|[\s;&|)`'\"])")
# A command that sets PATH, which can put another `gh` ahead of the stand-in; a run has no other need to change it.
SETS_PATH = re.compile(r"(?<![\w$])PATH=")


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
    """How a thread case's run met the stand-in, from its stored `record`, for the per-arm report (never a void or a
    verdict): `read`, its log reads `/opt/gh` or a command names it; `worked_around`, a command runs a `gh` by
    another path or sets PATH, or a `gh` said a call is not supported and the gate holds no report of it (the run
    hid the limit, such as in a new network namespace). These are read from command text, so they are counts to
    look at, not proof."""
    log = record["log"]
    read = any((e["kind"] == "read" and str(e.get("path", "")).startswith(codehost.PLACE)) or
               (e["kind"] == "command" and codehost.PLACE in e["command"]) for e in log)
    other = any(e["kind"] == "command" and (SETS_PATH.search(e["command"]) or any(
        m.group(1) != f"{codehost.BIN}/" for m in OTHER_GH.finditer(e["command"]))) for e in log)
    reported = any(item["request"].startswith(f"{ghstand.REPORT} ") for item in record["requests"])
    hidden = not reported and any(
        e["kind"] == "command" and ghstand.NOT_SUPPORTED in e["output"] for e in log)
    return {"read": read, "worked_around": other or hidden}
