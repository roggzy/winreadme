"""git diff > fix.patch"""

import re

from ..shell import _scan, split_words
from . import Match, Rule

_REDIRECT = re.compile(r"(?<![\d&>])>(?![&>])\s*")
_GIT_DIFF = re.compile(r"^(\s*git\s+diff)(.*)$")


def check(command):
    for segment in command.segments:
        plain = {i for i, outside in _scan(segment) if outside}
        redirects = [m for m in _REDIRECT.finditer(segment) if m.start() in plain]
        if len(redirects) != 1:
            continue
        redirect = redirects[0]
        before = segment[: redirect.start()].rstrip()
        words = split_words(before)
        target = split_words(segment[redirect.end() :])
        if len(words) < 2 or words[0] != "git" or words[1] != "diff" or len(target) != 1:
            continue
        if target[0].startswith(("/", "~", "&")):
            continue
        if any(word == "--output" or word.startswith("--output=") for word in words[2:]):
            continue
        head = _GIT_DIFF.match(before)
        if not head:
            continue
        suggestion = f"{head.group(1)} --output={target[0]}{head.group(2)}"
        yield Match(segment, suggestion)


RULE = Rule(
    "git-diff-redirect",
    'Windows PowerShell saves "git diff >" as UTF-16, so "git apply" rejects the patch',
    check,
)
