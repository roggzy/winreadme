"""Write errors with [Console]::Error.WriteLine instead of >&2 or 1>&2."""

import re

from ..shell import _scan, split_words
from . import Match, Rule

_REDIRECT = re.compile(
    r"(?:(?<=^)|(?<=\s))1>&\s*2(?=$|[\s<>;&|])|(?<![&>])(?<!\d)>&\s*2(?=$|[\s<>;&|])"
)
_NOTE = "Write errors with Write-Error or [Console]::Error.WriteLine(...) instead of >&2."


def _text(words):
    """Join the words that echo prints into one PowerShell string, or None if unsure."""
    if not words:
        return ""
    if words[0].startswith("-"):
        return None
    if (
        len(words) == 1
        and len(words[0]) >= 2
        and words[0][0] in "'\""
        and words[0][-1] == words[0][0]
    ):
        word = words[0]
        if word[0] == "'" and "'" not in word[1:-1]:
            return word
        if word[0] == "\"" and not any(mark in word[1:-1] for mark in ("\"", "\\", "$", "`")):
            return word
        return None
    text = " ".join(words)
    return None if any(mark in text for mark in "'\"\\$`*?[{}~") else f"\"{text}\""


def _has_other_redirect(segment, match, plain):
    """True when another unquoted redirection appears outside the matched >&2."""
    return any(
        i in plain and not (match.start() <= i < match.end()) and char in "<>"
        for i, char in enumerate(segment)
    )


def check(command):
    for segment in command.segments:
        if ">&" not in segment:
            continue
        plain = {i for i, outside in _scan(segment) if outside}
        matches = [m for m in _REDIRECT.finditer(segment) if m.start() in plain]
        if not matches:
            continue
        if len(matches) != 1 or _has_other_redirect(segment, matches[0], plain):
            yield Match(segment, note=_NOTE)
            continue
        match = matches[0]
        before = segment[: match.start()].rstrip()
        after = segment[match.end() :].lstrip()
        rest = " ".join(part for part in (before, after) if part)
        words = split_words(rest)
        if not words or words[0] != "echo":
            yield Match(segment, note=_NOTE)
            continue
        text = _text(words[1:])
        if text is None:
            yield Match(segment, note=_NOTE)
            continue
        yield Match(segment, f"[Console]::Error.WriteLine({text})")


RULE = Rule("stderr-redirect", "PowerShell doesn't support redirecting output with >&2", check)
