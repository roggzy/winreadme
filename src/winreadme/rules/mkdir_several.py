"""mkdir -p one two"""

from ..powershell import as_list, expand_paths
from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] != "mkdir":
            continue
        flags = [word for word in words[1:] if word.startswith("-")]
        folders = [word for word in words[1:] if not word.startswith("-")]
        # "mkdir -p one" works. Other flags, such as -m, take a value.
        if len(folders) > 1 and all(flag in ("-p", "--parents") for flag in flags):
            # mkdir-braces handles the whole list when a folder needs expansion.
            if expand_paths(folders) == folders:
                yield Match(segment, f"mkdir {as_list(folders)}")


RULE = Rule("mkdir-several", "PowerShell needs commas between several folders", check)
