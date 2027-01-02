"""NAME=value"""

import re

from ..powershell import read_assignment, set_variable
from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        assignments = [read_assignment(word) for word in split_words(segment)]
        # With a command after it, the inline-variable rule covers it. "(1 2)" is a list,
        # and "$?" is the result of the last command.
        if all(assignments) and not any(re.search(r"^\(|\$[^\w{(]", v) for _, v in assignments):
            yield Match(segment, "\n".join(set_variable(name, value) for name, value in assignments))


RULE = Rule("set-variable", 'PowerShell reads "NAME=value" as the name of a command', check)
