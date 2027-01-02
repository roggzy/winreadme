"""Running a .sh script needs Git Bash or WSL."""

from ..shell import split_words
from . import Match, Rule

NOTE = "Use Git Bash or WSL"


def _bare(word):
    if len(word) >= 2 and word[0] == word[-1] and word[0] in "'\"":
        return word[1:-1]
    return word


def _is_script(word):
    return _bare(word).endswith(".sh")


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if not words:
            continue
        first = _bare(words[0])
        runs_script = _is_script(words[0]) or (
            first in ("bash", "sh") and any(_is_script(word) for word in words[1:] if not word.startswith("-"))
        )
        if runs_script:
            yield Match(segment, note=NOTE)


RULE = Rule("shell-script", "Windows can't run a .sh script by itself", check)
