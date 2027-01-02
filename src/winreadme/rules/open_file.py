"""open URL and xdg-open file"""

from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if len(words) != 2:
            continue
        name, target = words
        if name not in ("open", "xdg-open"):
            continue
        # Options such as "open -a Safari" have no direct PowerShell match.
        if target.startswith("-"):
            continue
        yield Match(segment, f"Start-Process {target}")


RULE = Rule("open", 'PowerShell has no "open" or "xdg-open" command', check)
