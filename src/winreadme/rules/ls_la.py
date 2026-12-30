"""ls -la"""

from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if not words or words[0] != "ls":
            continue
        flags = [word for word in words[1:] if word.startswith("-")]
        # Only -la is covered here. Other ls flags need a PowerShell check first.
        if flags != ["-la"]:
            continue
        paths = [word for word in words[1:] if word != "-la"]
        suggestion = "Get-ChildItem -Force"
        if paths:
            suggestion += " " + " ".join(paths)
        yield Match(segment, suggestion)


RULE = Rule("ls-la", 'PowerShell has no "ls -la" option', check)
