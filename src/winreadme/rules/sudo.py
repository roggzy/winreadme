"""sudo command"""

from ..shell import split_words
from . import Match, Rule, fix_inner_command

NOTE = 'Open PowerShell with "Run as administrator" first'


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] != "sudo" or len(words) < 2:
            continue
        # With options such as "-u web", the rest is not simply a command.
        if words[1].startswith("-"):
            yield Match(segment, note=NOTE)
            continue
        suggestion, notes = fix_inner_command(" ".join(words[1:]), command.line, RULE)
        yield Match(segment, suggestion, "\n".join([NOTE, *notes]))


RULE = Rule("sudo", '"sudo" is missing or turned off on most Windows PCs', check)
