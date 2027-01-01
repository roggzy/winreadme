"""(cd app && npm install)"""

import re

from ..shell import split_operators, split_words
from . import Match, Rule

# Only pass through familiar commands with plain arguments. Other commands
# might need their own translation or change the shell's state.
_PROGRAMS = {"cargo", "cat", "dotnet", "git", "npm", "pnpm", "python", "yarn"}
_FOLDER = re.compile(r"""(['"]?)[\w.][\w./ -]*\1""", re.ASCII)
_ARGUMENT = re.compile(r"[\w.-][\w./-]*", re.ASCII)


def check(command):
    text = command.text
    if command.continued or not (text.startswith("(") and text.endswith(")")):
        return
    parts, operators = split_operators(text[1:-1])
    if operators != ["&&"]:
        return
    change, run = parts
    words = split_words(change)
    if len(words) != 2 or words[0] != "cd" or not _FOLDER.fullmatch(words[1]):
        return
    args = split_words(run)
    if not args or args[0] not in _PROGRAMS or not all(_ARGUMENT.fullmatch(a) for a in args[1:]):
        return
    # In PowerShell, cat is Get-Content. Only pass through a single file name.
    if args[0] == "cat" and (len(args) != 2 or args[1].startswith("-")):
        return
    yield Match(
        text,
        f"Push-Location {words[1]}\n{run}\nPop-Location",
        "Run one line at a time. If Push-Location fails, stop and skip both remaining lines.",
    )


RULE = Rule("subshell", "PowerShell doesn't run commands in parentheses in a separate shell", check)
