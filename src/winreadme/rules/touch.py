"""touch file"""

from ..powershell import BRACE_NOTE, as_list, expand_paths
from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] == "touch" and len(words) > 1 and not words[1].startswith("-"):
            expanded = expand_paths(words[1:])
            if expanded is None:
                yield Match(segment, note=BRACE_NOTE)
            else:
                yield Match(segment, f"New-Item -ItemType File {as_list(expanded)}")


RULE = Rule("touch", 'PowerShell has no "touch" command', check)
