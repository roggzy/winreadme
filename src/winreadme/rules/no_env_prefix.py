"""curl.exe $API_URL"""

import re

from ..powershell import read_assignment
from ..shell import split_words
from . import Match, Rule

_SINGLE_QUOTED = r"'[^']*'"
_DOUBLE_QUOTED = r'"(?:\\.|[^"\\])*"'
_VARIABLE = re.compile(r"(?<![\\\w])\$(?:\{([A-Z][A-Z0-9_]+)\}|([A-Z][A-Z0-9_]+)(?![a-z]))")
# PowerShell has some of these itself. The others have no Windows version.
_OTHERS = {"HOME", "PWD", "PID", "NULL", "PSHOME", "LASTEXITCODE", "USER", "SHELL", "HOSTNAME", "RANDOM"}


def _replace(match, loop_names):
    name = match.group(1) or match.group(2)
    if name in _OTHERS or name in loop_names:
        return match.group()
    following = match.string[match.end() :][:1]
    # Without the braces, "$env:A.b" and "$env:A:b" would be read as something else.
    return f"${{env:{name}}}" if following and following in ".:[" or match.group(1) else f"$env:{name}"


def _convert(word, loop_names):
    parts = re.split(f"({_DOUBLE_QUOTED}|{_SINGLE_QUOTED})", word)
    converted = "".join(
        p if p.startswith("'") else _VARIABLE.sub(lambda m: _replace(m, loop_names), p)
        for p in parts
    )
    # Without quotes, PowerShell reads "${env:A}.b" as the property b.
    if re.search(r"\$\{env:\w+\}[.\[]", converted) and not set(word) & set("'\""):
        return f'"{converted}"'
    return converted


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        # The export and inline-variable rules cover these. "set" is for the fish shell.
        if words[0] in ("export", "set") or read_assignment(words[0]):
            continue
        suggestion = " ".join(_convert(word, command.loop_names) for word in words)
        if suggestion != " ".join(words):
            yield Match(segment, suggestion)


RULE = Rule(
    "no-env-prefix", 'PowerShell reads a variable such as "$API_URL" as empty without "env:"', check
)
