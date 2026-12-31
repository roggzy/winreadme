"""for i in 1 2 3; do echo $i; done"""

import re

from ..shell import Command
from . import Match, Rule, load_rules

_LOOP = re.compile(r"^(?:for\s+\w+\s+in\s|(?:while|until)\s.*;\s*do(?:\s|$))", re.DOTALL)
# Plain items, and one command that uses the name only as a word of its own
_SIMPLE = re.compile(r"^for\s+(\w+)\s+in\s+([\w./ -]+?)\s*;\s*do\s+([^;|&`]+?)\s*;\s*done$")


def _items(text):
    # As a number, "01" would become 1.
    return ", ".join(
        item if re.match(r"(?:0|[1-9]\d*)$", item) else f'"{item}"' for item in text.split()
    )


def _needs_a_fix(step, name, line):
    """Whether another rule reports the command inside, so that it would still fail."""
    step = step.replace(f"${name}", "item")
    return any(True for rule in load_rules() for _ in rule.check(Command(text=step, line=line)))


def check(command):
    text = command.text
    if not _LOOP.match(text):
        return
    simple = _SIMPLE.match(text)
    name, items, step = simple.groups() if simple else ("", "", "")
    # "$i.txt" and "${i}" mean something else in PowerShell.
    plain = simple and not re.search(r"\$(?!%s(?![\w.:\[]))" % name, step)
    if plain and not _needs_a_fix(step, name, command.line):
        yield Match(text, f"foreach (${name} in {_items(items)}) {{ {step} }}")
    elif text.startswith("for"):
        yield Match(text, note="PowerShell writes it as: foreach ($name in $items) { commands }")
    else:
        yield Match(text, note="PowerShell writes it as: while (condition) { commands }")


RULE = Rule("loop", 'PowerShell doesn\'t understand loops with "do" and "done"', check)
