"""echo "PORT=3000" > .env"""

import re

from ..shell import _scan, split_words
from . import Match, Rule

_REDIRECT = re.compile(r"(?<![\d&>])(>>?)(?![&>])\s*")


def _text(words):
    """Join the words that echo prints into one PowerShell string, or None if unsure."""
    if any(word.startswith("-") for word in words[:1]):
        return None
    if len(words) == 1 and words[0][0] in "'\"" and words[0][-1] == words[0][0]:
        return None if "\\" in words[0] else words[0]
    text = " ".join(words)
    return None if any(mark in text for mark in "'\"\\`") else f'"{text}"'


def check(command):
    for segment in command.segments:
        plain = {i for i, outside in _scan(segment) if outside}
        redirects = [m for m in _REDIRECT.finditer(segment) if m.start() in plain]
        if len(redirects) != 1:
            continue
        redirect = redirects[0]
        words = split_words(segment[: redirect.start()])
        target = split_words(segment[redirect.end() :])
        # A path such as ~/.bashrc belongs to Linux or macOS anyway.
        if len(words) < 2 or words[0] != "echo" or len(target) != 1:
            continue
        if target[0].startswith(("/", "~", "&")):
            continue
        cmdlet = "Add-Content" if redirect.group(1) == ">>" else "Set-Content"
        text = _text(words[1:])
        if text is None:
            yield Match(segment, note=f"Write the file with {cmdlet} {target[0]} instead")
            continue
        suggestion = f"{cmdlet} {target[0]} {text}"
        note = ""
        if not text.isascii():
            suggestion += " -Encoding utf8"
            note = "Windows PowerShell 5.1 adds a byte order mark (BOM) to new UTF-8 files. Some programs can't read it."
            if cmdlet == "Add-Content":
                note += " Check that an existing file is UTF-8 before appending."
        yield Match(segment, suggestion, note=note)


RULE = Rule(
    "echo-to-file",
    'Windows PowerShell saves "echo ... >" as UTF-16, which many programs can\'t read',
    check,
)
