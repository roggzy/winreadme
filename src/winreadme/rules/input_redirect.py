"""Read a file with Get-Content instead of `<`."""

import re

from ..shell import _scan
from . import Match, Rule

_NOTE = "Check text that isn't English, because piping can change special characters"


def _plain(text):
    return {i for i, outside in _scan(text) if outside}


def _closes_placeholder(text, start, plain):
    """True when `<...>` closes with a `>` attached to the last word."""
    for i in range(start + 1, len(text)):
        if i not in plain or text[i] != ">":
            continue
        return not text[i - 1].isspace() and not _redirects_output(text, start, i)
    return False


def _redirects_output(text, start, i):
    """True for the `>` of `2>errors.log` and `2>&1`, but not of `<option 2>`."""
    if not re.search(r"\s\d+$", text[:i]):
        return False
    # Right behind `<`, a word is more often a placeholder than a file.
    return text[i + 1 : i + 2] == "&" or (text[start + 1].isspace() and bool(text[i + 1 :].strip()))


def _filename(text, start):
    """The file named after `<`, and where that name ends."""
    i = start
    while i < len(text) and text[i].isspace():
        i += 1
    if i >= len(text) or text[i] in "<>|&;(":
        return None
    begin = i
    if text[i] in "'\"":
        quote = text[i]
        i += 1
        while i < len(text) and text[i] != quote:
            i += 1
        if i >= len(text):
            return None
        i += 1
    else:
        while i < len(text) and not text[i].isspace() and text[i] not in "<>|&;":
            i += 1
    name = text[begin:i]
    return (i, name) if name else None


def _redirects(segment):
    plain = _plain(segment)
    found = []
    i = 0
    while i < len(segment):
        if i not in plain or segment[i] != "<":
            i += 1
            continue
        if segment[i : i + 2] == "<<" or (i > 0 and segment[i - 1] == "<"):
            i += 1
            continue
        if _closes_placeholder(segment, i, plain):
            i += 1
            continue
        parsed = _filename(segment, i + 1)
        if parsed is None:
            i += 1
            continue
        end, name = parsed
        start = i
        if start > 0 and segment[start - 1].isdigit() and (start - 1) in plain:
            start -= 1
        found.append((start, end, name))
        i = end
    return found


def check(command):
    for segment in command.segments:
        redirects = _redirects(segment)
        if len(redirects) != 1:
            continue
        start, end, name = redirects[0]
        before = segment[:start].rstrip()
        after = segment[end:].strip()
        rest = " ".join(part for part in (before, after) if part)
        if not rest:
            continue
        yield Match(segment, f"Get-Content {name} | {rest}", _NOTE)


RULE = Rule(
    "input-redirect",
    '"<" doesn\'t read a file in Windows PowerShell 5.1',
    check,
)
