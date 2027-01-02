"""npm start &"""

from ..shell import find_background_ampersand
from . import Match, Rule


def check(command):
    text = command.text.rstrip()
    if find_background_ampersand(text) < 0:
        return
    yield Match(text, note="Open a second window")


RULE = Rule(
    "trailing-ampersand",
    '"&" to run a command in the background doesn\'t work in Windows PowerShell 5.1',
    check,
)
