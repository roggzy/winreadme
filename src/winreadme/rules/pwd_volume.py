"""docker run -v $PWD:/app node"""

import re

from ..shell import split_words
from . import Match, Rule

_FOLDER = re.compile(r"\$PWD(?=:)|\$\(pwd\)")


def _fix(word):
    quoted = len(word) > 1 and word[0] == word[-1] == '"'
    text = word[1:-1] if quoted else word
    if "'" in word or '"' in text:
        return word
    # "$(pwd):/app" works, but without quotes it becomes two separate parts.
    if "$PWD:" in text or (not quoted and re.match(r"\$\(pwd\).", text)):
        return '"' + _FOLDER.sub("${PWD}", text) + '"'
    return word


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if words[0] not in ("docker", "docker-compose", "podman"):
            continue
        suggestion = " ".join(_fix(word) for word in words)
        if suggestion != " ".join(words):
            yield Match(segment, suggestion)


RULE = Rule("pwd-volume", "PowerShell needs quotes and braces around the current folder here", check)
