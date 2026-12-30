"""head and tail"""

from ..shell import split_words
from . import Match, Rule


def _parse(words):
    """Read a plain head or tail command, or return None when unsure."""
    name = words[0]
    count = None
    follow = False
    files = []
    index = 1
    while index < len(words):
        word = words[index]
        if word == "-n":
            if index + 1 >= len(words) or not words[index + 1].isdigit():
                return None
            count = words[index + 1]
            index += 2
            continue
        if word.startswith("-n") and word[2:].isdigit():
            count = word[2:]
            index += 1
            continue
        if word.startswith("-") and word[1:].isdigit():
            count = word[1:]
            index += 1
            continue
        if word == "-f" and name == "tail":
            follow = True
            index += 1
            continue
        if word.startswith("-"):
            return None
        files.append(word)
        index += 1
    if len(files) != 1:
        return None
    return name, count, follow, files[0]


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if not words or words[0] not in {"head", "tail"}:
            continue
        parsed = _parse(words)
        if parsed is None:
            continue
        name, count, follow, path = parsed
        if follow:
            suggestion = f"Get-Content {path} -Wait"
            if count is not None:
                suggestion = f"{suggestion} -Tail {count}"
        elif name == "head":
            suggestion = f"Get-Content {path} -TotalCount {count or 10}"
        else:
            suggestion = f"Get-Content {path} -Tail {count or 10}"
        yield Match(segment, suggestion)


RULE = Rule("head-tail", 'PowerShell has no "head" or "tail" command', check)
