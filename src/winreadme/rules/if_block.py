"""if [ -f .env ]; then echo yes; fi"""

import re

from ..shell import Command
from . import Match, Rule, load_rules

_IF = re.compile(r"^if\s+\[\[?\s")
# One test for a file or folder, and one command
_SIMPLE = re.compile(
    r"^if\s+\[(\[)?\s+(!\s+)?-[efd]\s+([^\s;$*`]+)\s+\](?(1)\])\s*;\s*then\s+([^;|&`$]+?)\s*;\s*fi$"
)


def _needs_a_fix(step, line):
    """Whether another rule reports the command inside, so that it would still fail."""
    return any(True for rule in load_rules() for _ in rule.check(Command(text=step, line=line)))


def check(command):
    text = command.text
    if not _IF.match(text):
        return
    simple = _SIMPLE.match(text)
    if simple and not _needs_a_fix(simple.group(4), command.line):
        _, negated, path, step = simple.groups()
        test = f"-not (Test-Path {path})" if negated else f"Test-Path {path}"
        yield Match(text, f"if ({test}) {{ {step} }}")
    else:
        yield Match(text, note="PowerShell writes it as: if (condition) { commands }")


RULE = Rule("if-block", 'PowerShell doesn\'t understand "if [ ... ]; then"', check)
