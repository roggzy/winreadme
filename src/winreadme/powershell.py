"""Helpers for writing the PowerShell version of a shell command."""

import re
from typing import List, Optional, Tuple

_ASSIGNMENT = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.DOTALL)
_VARIABLE = re.compile(r"\$(?:\{(\w+)\}|([A-Za-z_]\w*))")
_URL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://")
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
    # API_PATH can hold a URL, where the scheme and port need their colons.
    if name.endswith("PATH") and not _URL.match(value):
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
_JSON = re.compile(r"""'\s*[\[{][^']*"[^']*'""")


def escape_json(text: str) -> str:
    """Write '{"a":1}' as '{\\"a\\":1}', which Windows PowerShell 5.1 passes on correctly."""

    def escape(match: "re.Match[str]") -> str:
        json = match.group()
        before = text[: match.start()]
        # Leave it alone inside double quotes, or when somebody escaped it already.
        if before.count('"') % 2 or re.search(r"""[\[{]\s*\\\"""", json):
            return json
        # With no space outside the quotes, PowerShell splits the text at those inside them.
        # JSON ignores one behind the bracket. In a regex such as [^" ] it would change the meaning.
        parts = json.split('"')
        if (
            re.search(r"\s", "".join(parts[1::2]))
            and not re.search(r"\s", "".join(parts[::2]))
            and json[2] != "^"
        ):
            json = f"{json[:2]} {json[2:]}"
        # A backslash in front of a quote has to be doubled as well.
        return re.sub(r'(\\*)"', lambda quote: quote.group(1) * 2 + '\\"', json)

    return _JSON.sub(escape, text)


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
