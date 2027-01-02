"""The rules. Every file in this folder that defines RULE is picked up by itself."""

import pkgutil
from dataclasses import dataclass
from importlib import import_module
from typing import Callable, Iterable, List

from ..shell import Command, replace_commands


@dataclass(frozen=True)
class Match:
    """A problem in one command."""

    found: str
    # Commands that work in PowerShell. Leave empty when there is nothing to run.
    suggestion: str = ""
    # Advice for the reader, when commands alone don't say enough
    note: str = ""
    # True when Windows doesn't need this step at all, so it can be left out
    skip: bool = False


@dataclass(frozen=True)
class Rule:
    # Short name, used in reports and in "winreadme: ignore" comments
    id: str
    # One plain-English sentence saying what goes wrong
    message: str
    check: Callable[[Command], Iterable[Match]]
    # True when the suggestion rewrites the whole command, so that fixes from
    # other rules need to be included in it
    whole_command: bool = False


def load_rules() -> List[Rule]:
    rules = []
    for module in pkgutil.iter_modules(__path__):
        rule = getattr(import_module(f"{__name__}.{module.name}"), "RULE", None)
        if rule is not None:
            rules.append(rule)
    return sorted(rules, key=lambda rule: rule.id)


def fix_inner_command(text, line, outer_rule):
    """Apply the other segment rules to the command after a prefix."""
    notes = []
    for rule in load_rules():
        if rule.id == outer_rule.id or rule.whole_command:
            continue
        for match in rule.check(Command(text=text, line=line)):
            if match.found == text and not match.suggestion:
                text = ""  # the advice covers the whole command, even after a pipe was added
            else:
                text = replace_commands(text, {match.found: match.suggestion})
            if match.note:
                notes.append(match.note)
    return text, notes
