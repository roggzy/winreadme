"""Redirect output to $null instead of /dev/null."""

import re

from ..shell import _scan, split_words
from . import Match, Rule

_REDIRECT = re.compile(r"(?<![&>])>>?\s*/dev/null(?=\s|$|[<>])")
# curl writes the page to a file with -o/--output. On Windows that file is
# called NUL, and curl stops with an error when it is given /dev/null.
_CURL_OUTPUT = re.compile(r"(?<![\w-])(-o|--output)(\s+|=)/dev/null(?=\s|$|[<>])")


def fix_curl_output(segment):
    """Replace a curl output file of /dev/null with NUL."""
    plain = {i for i, outside in _scan(segment) if outside}

    def replace(match):
        if match.start() not in plain:
            return match.group()
        return f"{match.group(1)}{match.group(2)}NUL"

    return _CURL_OUTPUT.sub(replace, segment)


def check(command):
    for segment in command.segments:
        if "/dev/null" not in segment:
            continue
        plain = {i for i, outside in _scan(segment) if outside}

        def replace(match):
            if match.start() not in plain:
                return match.group()
            return match.group().replace("/dev/null", "$null")

        suggestion = _REDIRECT.sub(replace, segment)
        words = split_words(segment)
        if words and words[0] in {"curl", "curl.exe"}:
            suggestion = fix_curl_output(suggestion)
        if suggestion != segment:
            yield Match(segment, suggestion)


RULE = Rule("dev-null", "Windows PowerShell treats /dev/null as a file path", check)
