"""touch file"""

from ..powershell import as_list
from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] == "touch" and len(words) > 1 and not words[1].startswith("-"):
            yield Match(
                segment,
                f"New-Item -ItemType File {as_list(words[1:])}",
                note="Skip this step if the file already exists",
            )


RULE = Rule("touch", 'PowerShell has no "touch" command', check)
