#!/usr/bin/env python3
"""The stand-in `gh`: answers a run's `gh` calls from the recorded thread beside it, never from the code host.

The harness mounts this file as `bin/gh`, beside `ghanswers.py`, `ghcli.py` and `thread.json` in the
folder above it, read-only. It prints `ghanswers.outcome`'s answer. A `--jq` filter goes through the jail's `jq`
on each page body `gh` received, printing a string raw, null as an empty line and any other value compact, as
`gh --jq` prints them; a thread case lists `jq` in its tools.
On a limit it prints a plain "not supported" and exits 1, and first reports the call to the harness through the
run's gate, the one way out of the jail: a request line `REPORT <the call, URL-quoted>` to the jail's forwarder,
which the gate refuses and records. So the run gate voids the run on a call the stand-in really got
(`ghcalls.limit`), never on a guess from a command's text.
"""

import json
import shlex
import socket
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # bin/gh in the mount: its modules and thread are one folder up
NOT_SUPPORTED = "gh: not supported: "  # how a limit starts on stderr
REPORT = "STAND-IN-LIMIT"  # the first word of a limit's report to the gate
FORWARDER = ("127.0.0.1", 3128)  # the jail's way to the gate (`gate.PORT`), whatever the run did to its proxy variables


def report(argv, forwarder=FORWARDER):
    """Tell the harness, through the gate, that the stand-in did not answer `argv`. A run with no gate, such as a test
    outside a jail, has nowhere to report to."""
    line = f"{REPORT} {urllib.parse.quote(shlex.join(['gh', *argv]), safe='')} HTTP/1.1\r\n\r\n"
    try:
        with socket.create_connection(forwarder, timeout=10) as connection:
            connection.sendall(line.encode())
            connection.recv(256)  # the gate's refusal: the report is recorded before it answers
    except OSError:
        pass


def main(argv, root=ROOT, forwarder=FORWARDER):
    """Answer `argv` from `root`: write what `gh` would print, and return its exit code."""
    sys.path.insert(0, str(root))
    import ghanswers
    thread = json.loads((Path(root) / "thread.json").read_text(encoding="utf-8"))
    answer = ghanswers.outcome(argv, thread)
    if isinstance(answer, ghanswers.Limit):
        report(argv, forwarder)
        sys.stderr.write(f"{NOT_SUPPORTED}{answer.reason}\n")
        return 1
    stdout = answer.stdout
    if answer.jq is not None and answer.code == 0:
        stdout = ""
        for body in answer.pages or (answer.stdout,):
            try:
                done = subprocess.run(["jq", "-c", answer.jq], input=body, capture_output=True, text=True)
            except OSError:
                report(argv, forwarder)
                sys.stderr.write(f"{NOT_SUPPORTED}--jq needs jq, which this world does not have\n")
                return 1
            if done.returncode:
                sys.stderr.write(done.stderr)
                return 1
            stdout += "".join(_printed(json.loads(line)) for line in done.stdout.splitlines())
    sys.stdout.write(stdout)
    sys.stderr.write(answer.stderr)
    return answer.code


def _printed(value):
    """One `--jq` result as `gh` prints it: a string raw, null as an empty line, any other value compact."""
    if isinstance(value, str):
        return value + "\n"
    return "\n" if value is None else json.dumps(value, separators=(",", ":")) + "\n"


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
