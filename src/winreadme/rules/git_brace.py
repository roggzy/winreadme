"""git stash pop stash@{0}"""

from ..shell import split_words
from . import Match, Rule


def _quoted(word):
    return len(word) >= 2 and word[0] == word[-1] and word[0] in "'\""


def _needs_quotes(word):
    # PowerShell reads @{...} as a hash literal, so an unquoted git name breaks.
    return not _quoted(word) and "@{" in word and "}" in word


def _quote(segment):
    suggestion = segment
    start = 0
    for word in split_words(segment):
        if not _needs_quotes(word):
            continue
        index = suggestion.find(word, start)
        if index < 0:
            continue
        quoted = f'"{word}"'
        suggestion = suggestion[:index] + quoted + suggestion[index + len(word) :]
        start = index + len(quoted)
    return suggestion


def check(command):
    for segment in command.segments:
        suggestion = _quote(segment)
        if suggestion != segment:
            yield Match(segment, suggestion)


RULE = Rule(
    "git-brace",
    'PowerShell changes an unquoted name such as "stash@{0}"',
    check,
)
