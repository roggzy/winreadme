"""python ~/tools/setup.py"""

from ..powershell import read_assignment
from ..shell import split_words
from . import Match, Rule

# PowerShell runs these itself and understands "~". Other rules cover the second line.
_SKIPPED = {
    "cat", "cd", "cp", "dir", "echo", "ls", "mkdir", "mv", "pushd", "rm", "rmdir", "set", "sort",
    ".", "chmod", "curl", "export", "open", "source", "sudo", "touch",
}  # fmt: skip


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        name = words[0].lower()
        # "Get-Content" and the like are PowerShell commands too.
        if name in _SKIPPED or name.startswith(("get-", "set-", "new-")) or read_assignment(name):
            continue
        # PowerShell writes to "> ~/a.txt" itself, so that works.
        fixed = [
            "$HOME" + word[1:] if word.startswith("~/") and before[-1] not in "<>" else word
            for before, word in zip(words, words[1:])
        ]
        if fixed != words[1:]:
            yield Match(segment, " ".join(words[:1] + fixed))


RULE = Rule("tilde-path", 'Programs on Windows get "~/" as it is, and most can\'t read it', check)
