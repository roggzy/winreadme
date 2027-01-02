"""cp a.txt b.txt backup"""

from ..powershell import as_list
from ..shell import split_words
from . import Match, Rule

_RECURSIVE = {"-r", "-R", "--recursive"}


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] != "cp":
            continue
        flags = [word for word in words[1:] if word.startswith("-")]
        paths = [word for word in words[1:] if not word.startswith("-")]
        # One source and a destination already works, including "cp -r one two".
        # Other flags can take a value, so stay quiet when one is present.
        if len(paths) < 3 or any(flag not in _RECURSIVE for flag in flags):
            continue
        recurse = " -Recurse" if flags else ""
        sources, destination = paths[:-1], paths[-1]
        yield Match(segment, f"Copy-Item{recurse} {as_list(sources)} {destination}")


RULE = Rule("cp-several", "PowerShell needs commas between several files", check)
