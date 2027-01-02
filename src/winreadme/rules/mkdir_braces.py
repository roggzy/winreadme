"""mkdir -p src/{api,web}"""

from ..powershell import BRACE_NOTE, as_list, expand_paths
from ..shell import split_words
from . import Match, Rule


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] != "mkdir":
            continue
        flags = [word for word in words[1:] if word.startswith("-")]
        folders = [word for word in words[1:] if not word.startswith("-")]
        # Other flags, such as -m, take a value.
        if not folders or any(flag not in ("-p", "--parents") for flag in flags):
            continue
        expanded = expand_paths(folders)
        if expanded is None:
            yield Match(segment, note=BRACE_NOTE)
        elif expanded != folders:
            yield Match(segment, f"mkdir {as_list(expanded)}")


RULE = Rule("mkdir-braces", 'PowerShell doesn\'t expand "{a,b}" in a path', check)
