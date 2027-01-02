"""unset NAME"""

import re

from ..shell import split_words
from . import Match, Rule

NAME = re.compile(r"^[A-Za-z_]\w*$")


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if not words or words[0] != "unset" or len(words) < 2:
            continue
        names = words[1:]
        if any(name.startswith("-") or not NAME.match(name) for name in names):
            continue
        suggestion = "\n".join(f"Remove-Item Env:{name}" for name in names)
        yield Match(segment, suggestion)


RULE = Rule("unset", 'PowerShell has no "unset" command', check)
