"""Writing a file with a heredoc."""

import re

from ..shell import _scan, split_words
from . import Match, Rule

_MARKER = re.compile(r"(?<!<)<<-?\s*(['\"]?)(\w+)\1")
# A here-string ends at a line that starts with this, so such a line can't be kept.
_CLOSER = re.compile(r"^'@")


def _marker(segment: str):
    plain = {i for i, outside in _scan(segment) if outside}
    for match in _MARKER.finditer(segment):
        if match.start() in plain:
            return match
    return None


def _target(segment: str):
    """Return the file, the redirect, and whether the marker was quoted."""
    marker = _marker(segment)
    if marker is None or "<<-" in marker.group(0):
        return None

    before = split_words(segment[: marker.start()])
    after = split_words(segment[marker.end() :])
    quoted = marker.group(1)

    if len(before) == 3 and before[0] == "cat" and before[1] in {">", ">>"} and not after:
        return before[2], before[1], quoted, marker.group(2)
    if len(before) == 1 and before[0] == "cat" and len(after) == 2 and after[0] in {">", ">>"}:
        return after[1], after[0], quoted, marker.group(2)
    return None


def _literal(lines, quoted: str) -> bool:
    if any(_CLOSER.match(line) for line in lines):
        return False
    if quoted:
        return True
    # An unquoted marker lets bash expand the body. A literal here-string would not.
    return not any(mark in line for line in lines for mark in ("$", "`", "\\"))


def check(command):
    if command.heredoc is None or command.operators:
        return
    for segment in command.segments:
        parsed = _target(segment)
        if parsed is None:
            continue
        path, redirect, quoted, closer = parsed
        if not _literal(command.heredoc, quoted):
            continue
        body = "\n".join(command.heredoc)
        write = "Add-Content" if redirect == ">>" else "Set-Content"
        yield Match(
            "\n".join([segment, *command.heredoc, closer]),
            f"@'\n{body}\n'@ | {write} {path}",
            "Put the closing '@ at the start of its line",
        )


RULE = Rule("heredoc", 'PowerShell doesn\'t support writing a file with "<<"', check)
