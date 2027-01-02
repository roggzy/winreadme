"""Work out which operating system a heading, sentence or comment is about."""

import re

_UNIX = re.compile(
    r"\b(?:mac ?os(?: ?x)?|mac(?!(?:\s+|-)address(?:es)?\b)|os ?x|"
    r"linux|unix|posix|ubuntu|debian|fedora|centos|homebrew)\b",
    re.IGNORECASE,
)
_WINDOWS = re.compile(r"\b(?:windows|powershell|cmd\.exe|win(?:10|11|32|64))\b", re.IGNORECASE)
_EXCLUDES_WINDOWS = re.compile(
    r"\b(?:non-|except\s+|not\s+on\s+|does(?:n['’]t|\s+not)\s+work\s+on\s+)windows\b",
    re.IGNORECASE,
)
# These run on Windows, but give the reader a Linux-style shell.
_UNIX_SHELL_ON_WINDOWS = re.compile(
    r"\b(?:wsl2?|windows subsystem for linux|git bash)\b", re.IGNORECASE
)


def mentions_windows(text: str) -> bool:
    # A separate Windows alternative can still follow an exclusion in the same line.
    return bool(_WINDOWS.search(_EXCLUDES_WINDOWS.sub(" ", text)))


def is_unix_only(text: str) -> bool:
    """True for "On macOS and Linux:", false for "Linux and Windows"."""
    if _UNIX_SHELL_ON_WINDOWS.search(text):
        return True
    unix_label = _UNIX.search(text) or _EXCLUDES_WINDOWS.search(text)
    return bool(unix_label) and not mentions_windows(text)


def is_windows_only(text: str) -> bool:
    """True for "On Windows:", false for "Linux and Windows"."""
    return mentions_windows(text) and not _UNIX.search(text)
