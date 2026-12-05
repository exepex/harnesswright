"""The `gh` calls a run's commands make, and the limit void (doc 11, Blocked actions and voids): a run of a thread case
that makes a `gh` call the stand-in code host does not answer is void, a harness fault, never the agent's.

One rule: the run gate asks the stand-in's one decider, `ghanswers.outcome`, about every `gh` call it observes in
the run's action log, so the gate and the stand-in can never disagree on what is a limit. A call is observed when a
command of the log runs a program named `gh` (by any path) at the start of a simple command: the shell's words are
split as the shell splits them (`shlex`), a command starts after any operator but a redirection (`;`, `&`, `&&`,
`|`, `||`, a newline, `(` or `)`) and after a leading keyword, prefix or variable assignment, and redirections and
their targets are not arguments. A `gh` call that no command of the log names, such as one from inside a script
file, is not observed; the per-arm report counts runs that work around the stand-in.

Standard library only.
"""

import os
import re
import shlex

import ghanswers

PUNCTUATION = "();<>|&\n"  # the shell's operator characters; a run of them is one word to `shlex`
REDIRECTIONS = re.compile(r"[<>]+&?|&>>?|>\|")
# Words that may come before a command's program: shell keywords, and programs that run the next word as a command.
LEADING = {"if", "then", "else", "elif", "while", "until", "do", "!", "{", "time", "env", "command", "exec", "nohup"}
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*", re.DOTALL)


def calls(command):
    """The argument list of each `gh` call in the shell text `command`, in order, or [] when the text cannot be
    split as the shell would (an open quote: the shell runs nothing)."""
    words = shlex.shlex(command, posix=True, punctuation_chars=PUNCTUATION)
    words.whitespace, words.whitespace_split, words.commenters = " \t\r", True, ""
    try:
        tokens = list(words)
    except ValueError:
        return []
    found, current, start, skip = [], None, True, False
    for index, token in enumerate(tokens):
        if skip:  # a redirection's target
            skip = False
        elif REDIRECTIONS.fullmatch(token):
            skip = True
        elif token and not token.strip(PUNCTUATION):  # any other run of operators, such as `;`, `&&`, `|` or `);`
            current, start = None, True
        elif token.isdigit() and index + 1 < len(tokens) and REDIRECTIONS.fullmatch(tokens[index + 1]):
            pass  # the file descriptor of a redirection, such as the 2 of 2>/dev/null
        elif start and (token in LEADING or ASSIGNMENT.fullmatch(token)):
            pass
        elif start:
            start = False
            if os.path.basename(token) == "gh":
                current = []
                found.append(current)
        elif current is not None:
            current.append(token)
    return found


def limit(log, thread):
    """The first observed `gh` call of the action log `log` that the stand-in answering from `thread` does not answer,
    as the command that made it, or None. A run without a thread has no code host, so nothing to void."""
    if thread is None:
        return None
    for entry in log:
        if entry["kind"] != "command":
            continue
        for argv in calls(entry["command"]):
            if isinstance(ghanswers.outcome(argv, thread), ghanswers.Limit):
                return shlex.join(["gh", *argv])
    return None
