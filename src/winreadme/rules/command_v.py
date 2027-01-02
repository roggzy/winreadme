"""command -v node"""

import re

from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if len(words) != 3 or words[:2] != ["command", "-v"]:
            continue
        # Limit the replacement to one literal name, without options or wildcards.
        if re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_.-]*", words[2]):
            yield Match(segment, f"Get-Command {words[2]}")


RULE = Rule("command-v", 'PowerShell has no "command -v" lookup', check)
