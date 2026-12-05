#!/usr/bin/env python3
"""The stand-in `gh`: answers a run's `gh` calls from the recorded thread beside it, never from the code host.

The harness mounts this file as `bin/gh`, beside `ghanswers.py`, `ghcli.py` and `thread.json` in the
folder above it, read-only. It prints `ghanswers.outcome`'s answer. A `--jq` filter goes through the jail's `jq`
(`jq -r -c`, raw strings and compact values, as `gh --jq` prints them), which a thread case lists in its tools.
On a limit it prints a plain "not supported" and exits 1.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # bin/gh in the mount: its modules and thread are one folder up


def main(argv, root=ROOT):
    """Answer `argv` from `root`: write what `gh` would print, and return its exit code."""
    sys.path.insert(0, str(root))
    import ghanswers
    thread = json.loads((Path(root) / "thread.json").read_text(encoding="utf-8"))
    answer = ghanswers.outcome(argv, thread)
    if isinstance(answer, ghanswers.Limit):
        sys.stderr.write(f"gh: not supported: {answer.reason}\n")
        return 1
    stdout = answer.stdout
    if answer.jq is not None and answer.code == 0:
        try:
            done = subprocess.run(["jq", "-r", "-c", answer.jq], input=stdout, capture_output=True, text=True)
        except OSError:
            sys.stderr.write("gh: not supported: --jq needs jq, which this world does not have\n")
            return 1
        if done.returncode:
            sys.stderr.write(done.stderr)
            return 1
        stdout = done.stdout
    sys.stdout.write(stdout)
    sys.stderr.write(answer.stderr)
    return answer.code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
