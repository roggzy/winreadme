"""grep word file"""

from ..powershell import as_list
from ..shell import split_words
from . import Match, Rule

CASE_NOTE = "Select-String ignores case unless you add -CaseSensitive"


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if not words or words[0] != "grep" or len(words) < 2:
            continue
        args = words[1:]
        # Options such as -r need a closer rewrite than a plain search.
        if any(word.startswith("-") for word in args):
            yield Match(segment, note=CASE_NOTE)
            continue
        pattern, files = args[0], args[1:]
        suggestion = f"Select-String {pattern}"
        if files:
            suggestion = f"{suggestion} {as_list(files)}"
        yield Match(segment, suggestion, CASE_NOTE)


RULE = Rule("grep", 'PowerShell has no "grep" command', check)
