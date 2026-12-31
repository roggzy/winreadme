"""npm start &"""

from ..shell import _scan
from . import Match, Rule


def _has_background_ampersand(text: str) -> bool:
    plain = {i for i, is_plain in _scan(text) if is_plain}
    for i in sorted(plain):
        if text[i] != "&":
            continue
        prev = text[i - 1] if i > 0 else ""
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if prev in ("&", ">", "<", "|") or nxt in ("&", ">"):
            continue
        if not text[:i].strip():
            continue
        return True
    return False


def check(command):
    text = command.text.rstrip()
    if not _has_background_ampersand(text):
        return
    yield Match(text, note="Open a second window")


RULE = Rule(
    "trailing-ampersand",
    '"&" to run a command in the background doesn\'t work in Windows PowerShell 5.1',
    check,
)
