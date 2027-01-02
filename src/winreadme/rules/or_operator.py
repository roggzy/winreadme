"""first || second"""

import re

from . import Match, Rule

_OPERATOR = re.compile(r"&&|\|\||;|\|")


def _has_operator(segment):
    """True when a segment hides another operator outside quotes.

    A grouped fallback such as "(echo failed && exit 1)" still contains
    "&&", which PowerShell 5.1 cannot run, so it must not be suggested.
    Quoted text such as echo "x && y" is data and stays translatable.
    """
    quote = ""
    i = 0
    while i < len(segment):
        char = segment[i]
        if char == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            if char == quote:
                quote = ""
        elif char in "'\"`":
            quote = char
        elif _OPERATOR.match(segment, i):
            return True
        i += 1
    return False


def check(command):
    if "||" not in command.operators:
        return
    if "&&" in command.operators:
        yield Match(
            command.text,
            "",
            'Commands that mix "&&" and "||" are hard to translate safely',
        )
        return
    segments = command.segments
    only_or = (
        set(command.operators) == {"||"}
        and len(segments) == len(command.operators) + 1
        and not any(_has_operator(segment) for segment in segments)
    )
    if only_or and "true" in segments:
        # Windows has no "true" command, so a guard around it would not run.
        yield Match(
            command.text,
            "",
            '"true" has no Windows equivalent, so there is no '
            "automatic suggestion",
        )
    elif only_or:
        lines = [segments[0]]
        lines.extend(f"if (-not $?) {{ {part} }}" for part in segments[1:])
        yield Match(
            command.text,
            "\n".join(lines),
            "Run the next command only when the previous one fails",
        )
    else:
        yield Match(
            command.text,
            "",
            'Commands that combine "||" with other operators are hard to '
            "translate safely, so there is no automatic suggestion",
        )


RULE = Rule(
    "or-operator", '"||" doesn\'t work in Windows PowerShell 5.1', check, whole_command=True
)
