"""echo `whoami`"""

import re

from ..powershell import read_assignment
from ..shell import split_words
from . import Match, Rule

_BACKTICKS = re.compile(r"(?<!\\)`([^`\\]+)`")


def _convert(word):
    if word[0] == "'" and word[-1] == "'":
        return word  # single quotes keep the text as it is, in both shells
    converted = _BACKTICKS.sub(r"$(\1)", word)
    if converted == word or _BACKTICKS.fullmatch(word) or word[0] == '"':
        return converted
    # Without quotes, PowerShell would split "$(pwd)/docs" into two parts.
    return f'"{converted}"' if '"' not in word and "'" not in word else word


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        # A sentence that somebody put into a shell block, not a command
        if not re.match(r"[a-z./~]", words[0]):
            continue
        # The export rule already explains how to set a variable.
        if words[0] == "export" or read_assignment(words[0]):
            continue
        suggestion = " ".join(_convert(word) for word in words)
        if suggestion != " ".join(words):
            yield Match(segment, suggestion)


RULE = Rule("backticks", "PowerShell doesn't run a command inside backticks", check)
