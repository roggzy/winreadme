"""which command"""

from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if len(words) == 2 and words[0] == "which" and not words[1].startswith("-"):
            yield Match(segment, f"(Get-Command {words[1]}).Source")


RULE = Rule("which", 'PowerShell has no "which" command', check)
