"""python check.py *.txt"""

import re

from ..shell import split_words
from . import Match, Rule

# Programs that leave "*" to the shell. Many others, such as git, read it themselves.
_PROGRAMS = {"node", "python", "python3", "py", "ruby", "perl"}
_PATTERN = re.compile(r"^[\w./*?-]*\*[\w./*?-]*$")


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] not in _PROGRAMS:
            continue
        patterns = [w for w in words[1:] if _PATTERN.match(w) and not w.startswith("-")]
        if not patterns:
            continue
        if any("**" in pattern for pattern in patterns):
            yield Match(segment, note="List the files with Get-ChildItem -Recurse instead")
            continue
        fixed = [_files(word) if word in patterns else word for word in words]
        yield Match(segment, " ".join(fixed))


def _files(pattern):
    # -Name leaves out the folder, so it only fits a pattern without one.
    if "/" in pattern:
        return f"(Get-ChildItem {pattern}).FullName"
    return f"(Get-ChildItem {pattern} -Name)"


RULE = Rule("wildcard", 'PowerShell passes "*" on to a program instead of a list of files', check)
