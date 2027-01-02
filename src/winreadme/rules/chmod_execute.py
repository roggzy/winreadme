"""chmod +x script.sh"""

import re

from ..shell import split_words
from . import Match, Rule

MAKES_EXECUTABLE = re.compile(r"^(?:[ugoa]*\+[rw]*x|0?7[0-7]{2})$")


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] == "chmod" and any(MAKES_EXECUTABLE.match(word) for word in words[1:]):
            yield Match(segment, note="Skip this step: Windows files don't need it", skip=True)


RULE = Rule("chmod-execute", 'Windows has no "chmod" command', check)
