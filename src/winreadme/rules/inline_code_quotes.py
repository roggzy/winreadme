"""python -c 'print("hi")' / node -e 'console.log("hi")'"""

from ..shell import split_words
from . import Match, Rule

INLINE_FLAGS = {"python": "-c", "python3": "-c", "node": "-e"}
UNSAFE_INNER = ("'", "$", "`")


def _inline_code(segment, name, flag):
    """Return (code, trailing args) for a single-quoted inline code argument."""
    prefix = f"{name} {flag} "
    if not segment.startswith(prefix):
        return None
    rest = segment[len(prefix):].strip()
    if not rest.startswith("'") or "'" not in rest[1:]:
        return None
    end = rest.rfind("'")
    if end == 0:
        return None
    return rest[1:end], rest[end + 1:].strip()


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if len(words) < 3:
            continue
        name, flag = words[0], words[1]
        if INLINE_FLAGS.get(name) != flag:
            continue
        parsed = _inline_code(segment, name, flag)
        if parsed is None:
            continue
        code, tail = parsed
        if '"' not in code:
            continue
        if any(char in code for char in UNSAFE_INNER):
            yield Match(segment, note="Put the code in a file; nested quotes do not survive PowerShell 5.1")
            continue
        swapped = '"' + code.replace('"', "'") + '"'
        suggestion = f"{name} {flag} {swapped}"
        if tail:
            suggestion += " " + tail
        yield Match(segment, suggestion)


RULE = Rule(
    "inline-code-quotes",
    'PowerShell 5.1 removes the double quotes from python -c and node -e code',
    check,
)
