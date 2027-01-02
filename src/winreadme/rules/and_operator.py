"""first && second"""

from ..shell import find_background_ampersand
from . import Match, Rule


def check(command):
    # "||" needs a different answer, so leave commands that mix the two.
    if "&&" in command.operators and "||" not in command.operators:
        # A pipe has to stay on one line, so only split when there are none.
        only_and = set(command.operators) == {"&&"}
        background = find_background_ampersand(command.text)
        # A mid-line & starts concurrent work, so splitting it into sequential steps is unsafe.
        can_split = only_and and (background < 0 or background == len(command.text.rstrip()) - 1)
        suggestion = "\n".join(command.segments) if can_split else ""
        yield Match(command.text, suggestion, "Run each command on its own line")


RULE = Rule(
    "and-operator", '"&&" doesn\'t work in Windows PowerShell 5.1', check, whole_command=True
)
