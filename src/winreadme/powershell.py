"""Helpers for writing the PowerShell version of a shell command."""

import re
from typing import List, Optional, Tuple

_ASSIGNMENT = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.DOTALL)
_VARIABLE = re.compile(r"\$(?:\{(\w+)\}|([A-Za-z_]\w*))")
# PowerShell has these under the same name, so they can stay as they are.
_SHARED_VARIABLES = {"HOME", "PWD"}
# In bash, pairs of backslashes come first. Only an odd one escapes the dollar.
_ESCAPES_AND_VARIABLES = re.compile(r"\\[\\$]|" + _VARIABLE.pattern)


def read_assignment(word: str) -> Optional[Tuple[str, str]]:
    """Split "NAME=value", or return None for anything else."""
    match = _ASSIGNMENT.match(word)
    return (match.group(1), match.group(2)) if match else None


def set_variable(name: str, value: str) -> str:
    """Write NAME=value the PowerShell way."""
    return f"$env:{name} = {_quote(name, value)}"


def _quote(name: str, value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value  # single quotes mean the same thing in both shells
    if len(value) >= 2 and value[0] == value[-1] == '"':
        value = value[1:-1]
    elif value == "~" or value.startswith("~/"):
        # Bash expands an unquoted home directory before storing the value.
        value = "$HOME" + value[1:]
    if name.endswith("PATH"):
        value = value.replace(":", ";")  # Windows separates folders with ";"

    def convert(match: "re.Match[str]") -> str:
        if match.group() == r"\$":
            return "`$"  # PowerShell escapes a dollar sign with a backtick.
        if match.group() == r"\\":
            return "\\"
        variable = match.group(1) or match.group(2)
        if variable in _SHARED_VARIABLES:
            return f"${{{variable}}}" if value[match.end() :][:1] == ":" else f"${variable}"
        return f"${{env:{variable}}}"

    pattern = _ESCAPES_AND_VARIABLES if r"\$" in value else _VARIABLE
    converted = pattern.sub(convert, value)
    # Too shell-specific to translate safely, so show the shape instead.
    if any(mark in value for mark in ('"', "`", "$(", ":-")):
        return '"value"'
    return f'"{converted}"'


# Commands that run inside PowerShell, so nothing happens to their text on the way
OWN_COMMANDS = {
    "cat", "cd", "cp", "dir", "echo", "ls", "mkdir", "mv", "rm", "rmdir", "set", "sort", "tee",
    "printf", "write-host", "write-output", "set-content", "add-content", "new-item",
}  # fmt: skip
JSON_NOTE = (
    r"""PowerShell doesn't know \" inside double quotes. Write \`" there, and $env:NAME for $NAME"""
)
PIECES_NOTE = (
    r"""Put the JSON in one pair of double quotes, with \`" for each " and $env:NAME for $NAME"""
)
_JSON = re.compile(r'\s*[\[{].*"', re.DOTALL)
_QUOTED = re.compile(r"""\\.|'[^']*'|"(?:\\.|[^"\\])*\"""", re.DOTALL)
# The same word goes on behind a closing quote.
_JOINED = re.compile(r"[^\s)<>]")
# What a backslash is for inside double quotes in bash. In front of anything else it stays.
_ESCAPED = re.compile(r"""\\(["\\$`])""")


def escape_json(text: str) -> str:
    """Write '{"a":1}' as '{\\"a\\":1}', which Windows PowerShell 5.1 passes on correctly."""
    return _QUOTED.sub(lambda match: _escape(match) or match.group(), text)


def json_note(text: str) -> str:
    """Advice for JSON that has a variable in it, or goes on behind its closing quote."""
    for match in _QUOTED.finditer(text):
        if _escape(match) is None:
            return JSON_NOTE if match.group()[0] == '"' else PIECES_NOTE
    return ""


def _escape(match: "re.Match[str]") -> Optional[str]:
    """Rewrite one quoted text if it is JSON. None means that this can't be done for it alone."""
    quoted = match.group()
    json = quoted[1:-1]
    joined = _JOINED.match(match.string, match.end())
    if quoted[0] == '"':
        rest = _ESCAPED.sub("", json)
        json = _ESCAPED.sub(r"\1", json)
        if json.startswith("[^"):
            return quoted  # a regex such as "[^\" ]"
        if _JSON.match(json) and (joined or "$" in rest or "`" in rest):
            return None
    # Leave it alone when somebody escaped it already.
    if not _JSON.match(json) or re.search(r"""[\[{]\s*\\\"""", json):
        return quoted
    if joined:
        return quoted if json.startswith("[^") else None
    # With no space outside the quotes, PowerShell splits the text at those inside them.
    # JSON ignores one behind the bracket. In a regex such as [^" ] it would change the meaning.
    parts = json.split('"')
    if (
        re.search(r"\s", "".join(parts[1::2]))
        and not re.search(r"\s", "".join(parts[::2]))
        and json[1] != "^"
    ):
        json = f"{json[0]} {json[1:]}"
    # A backslash in front of a quote has to be doubled as well.
    json = re.sub(r'(\\*)"', lambda quote: quote.group(1) * 2 + '\\"', json)
    return "'" + json.replace("'", "''") + "'"


def as_list(items: List[str]) -> str:
    """PowerShell separates several items with commas."""
    return ", ".join(items)


# A comma inside braces is Bash brace expansion. "${NAME}" is a variable.
_BRACE = re.compile(r"(?<!\$)\{([^{}]+,[^{}]+)\}")
_RANGE = re.compile(r"(?<!\$)\{(?:-?\d+\.\.-?\d+|[a-zA-Z]\.\.[a-zA-Z])(?:\.\.-?\d+)?\}")
BRACE_NOTE = "Write out each path separately, with commas between the paths."


def expand_paths(paths: List[str]) -> Optional[List[str]]:
    """Expand simple Bash brace lists in order, or give advice for the whole command."""
    expanded = []
    for path in paths:
        if len(path) >= 2 and path[0] in "'\"" and path[-1] == path[0]:
            expanded.append(path)
            continue
        # Don't guess which commas are literal in partially quoted or escaped paths.
        if _BRACE.search(path) and any(char in path for char in ("'", '"', "\\")):
            return None
        pending = [path]
        while pending:
            word = pending.pop()
            if _RANGE.search(word):
                return None
            match = _BRACE.search(word)
            if not match:
                expanded.append(word)
                continue
            prefix, suffix = word[: match.start()], word[match.end() :]
            parts = match.group(1).split(",")
            # Repeated lists multiply. Avoid suggesting a huge or partial command.
            if len(expanded) + len(pending) + len(parts) > 256:
                return None
            for part in reversed(parts):
                target = prefix + part + suffix
                if not target or target.startswith("-"):
                    return None
                pending.append(target)
    return expanded
