"""curl -fsSL url"""

import re

from ..powershell import escape_json, json_note
from ..shell import _scan, split_words
from . import Match, Rule
from .dev_null import fix_curl_output

INSTALL_NOTE = "Windows has no sh, so this installer command will not run"
SHELLS = {"sh", "bash"}
_TILDE_PATH = re.compile(r"(?<=\s)~/")


def _fix_tilde_paths(segment):
    """Replace unquoted ~/ paths with $HOME/, except after < or > redirects."""
    if "~/" not in segment:
        return segment
    plain = {i for i, outside in _scan(segment) if outside}

    def replace(match):
        if match.start() not in plain:
            return match.group()
        before = segment[: match.start()].rstrip()
        if before and before[-1] in "<>" and len(before) - 1 in plain:
            return match.group()
        return "$HOME/"

    return _TILDE_PATH.sub(replace, segment)


def _piped_to_shell(command, index):
    if index >= len(command.operators) or command.operators[index] != "|":
        return False
    if index + 1 >= len(command.segments):
        return False
    words = split_words(command.segments[index + 1])
    return bool(words) and words[0] in SHELLS


def check(command):
    for index, segment in enumerate(command.segments):
        words = split_words(segment)
        if not words or words[0] != "curl":
            continue
        installer = _piped_to_shell(command, index)
        has_options = any(word.startswith("-") for word in words[1:])
        if installer:
            yield Match(segment, note=INSTALL_NOTE)
        elif has_options:
            fixed = _fix_tilde_paths(fix_curl_output(segment))
            suggestion = "curl.exe" + escape_json(fixed[len("curl") :])
            yield Match(segment, suggestion, json_note(segment))


RULE = Rule("curl", 'In Windows PowerShell, "curl" is not the real curl command', check)
