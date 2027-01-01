"""cd -"""

from ..shell import split_words
from . import Match, Rule

NOTE = "Use Push-Location <folder> instead of cd <folder>, then go back with Pop-Location"


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words == ["cd", "-"]:
            yield Match(segment, note=NOTE)


RULE = Rule("cd-previous", '"cd -" doesn\'t go to the previous folder in PowerShell', check)
