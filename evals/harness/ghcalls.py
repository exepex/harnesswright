"""The limit void (doc 11, Blocked actions and voids): a run of a thread case that makes a `gh` call the stand-in code
host does not answer is void, a harness fault, never the agent's.

One rule: the stand-in sees every call that really reaches it, so it alone says which it did not answer. On a limit
it reports the call through the run's gate (`ghstand.report`), whose record of requests the run cannot change, and
the run gate voids the run on that record. Nothing is guessed from a command's text, so a line continuation, a
quote, a variable, a script file or a branch the shell never ran cannot void a sound run or hide a limit. A request
that starts with the report's word in a run without a thread voids nothing: that run has no stand-in.

Standard library only.
"""

import urllib.parse

import ghstand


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
