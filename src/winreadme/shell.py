"""Split shell examples into commands, without ever running them."""

import re
from dataclasses import dataclass
from typing import Dict, Iterator, List, Tuple

from .labels import is_unix_only
from .markdown import Block

_PROMPT = re.compile(r"^\s*(?:\([\w.-]+\)\s*)?(?:[\w.-]+@[\w.-]+:[^\s$%]+)?[$%❯➜]\s+")
_HEREDOC = re.compile(r"(?<!<)<<-?\s*(['\"]?)(\w+)\1")
_OPERATOR = re.compile(r"&&|\|\||;|\|")
_SEPARATOR = re.compile(_OPERATOR.pattern + r"|\n")


def _scan(text: str) -> Iterator[Tuple[int, bool]]:
    """Yield each position, and whether it is outside quotes and brackets."""
    quote = ""
    depth = 0
    i = 0
    while i < len(text):
        char = text[i]
        if char == "\\" and quote != "'":
            yield i, False
            if i + 1 < len(text):
                yield i + 1, False
            i += 2
            continue
        plain = False
        if quote:
            if char == quote:
                quote = ""
        elif char in "'\"`":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        else:
            plain = depth == 0
        yield i, plain
        i += 1
    if quote:
        yield len(text), False  # marks a quote that was never closed


def find_background_ampersand(text: str) -> int:
    """Find the first background &, or return -1 for quotes, redirections, && and |&."""
    for i, plain in _scan(text):
        if not plain or text[i] != "&":
            continue
        prev = text[i - 1] if i else ""
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if prev in ("&", ">", "<", "|") or nxt in ("&", ">"):
            continue
        if text[:i].strip():
            return i
    return -1


def _has_open_quote(text: str) -> bool:
    return any(i == len(text) for i, _ in _scan(text))


def _heredoc_end(code: str) -> str:
    """The word that ends the heredoc in "cat <<EOF", or "" when there is none."""
    for match in _HEREDOC.finditer(code):
        before = code[: match.start()]
        in_sum = before.rfind("((") > before.rfind("))")
        in_command = before.rfind("$(") > before.rfind(")")
        if in_sum or (_has_open_quote(before) and not in_command):
            continue
        end = match.group(2)
        # In "$(cat <<EOF ...)" the quotes have brought the contents along already.
        if end not in (line.strip() for line in code.splitlines()[1:]):
            return end
    return ""


def split_comment(text: str) -> Tuple[str, str]:
    """Split "npm start  # run it" into the command and its comment."""
    for i, plain in _scan(text):
        if plain and text[i] == "#" and (i == 0 or text[i - 1].isspace()):
            return text[:i].rstrip(), text[i:]
    return text.rstrip(), ""


def split_words(text: str) -> List[str]:
    """Split on spaces, keeping quoted parts (and their quotes) together."""
    words: List[str] = []
    current = ""
    for i, plain in _scan(text):
        if i == len(text):
            break
        if plain and text[i].isspace():
            if current:
                words.append(current)
            current = ""
        else:
            current += text[i]
    if current:
        words.append(current)
    return words


def split_operators(text: str) -> Tuple[List[str], List[str]]:
    """Split "a && b | c" into ["a", "b", "c"] and ["&&", "|"]."""
    plain = {i for i, is_plain in _scan(text) if is_plain}
    segments: List[str] = []
    operators: List[str] = []
    start = 0
    for match in _OPERATOR.finditer(text):
        if match.start() in plain:
            segments.append(text[start : match.start()].strip())
            operators.append(match.group())
            start = match.end()
    segments.append(text[start:].strip())
    return segments, operators


def replace_commands(text: str, fixes: Dict[str, str]) -> str:
    """Replace whole commands, and leave longer ones that contain the same text."""
    plain = {i for i, is_plain in _scan(text) if is_plain}
    ends = [m.span() for m in _SEPARATOR.finditer(text) if m.start() in plain]
    result = ""
    start = 0
    for end, following in ends + [(len(text), len(text))]:
        part = text[start:end]
        command = part.strip()
        if command in fixes:
            part = part.replace(command, fixes[command])
        result += part + text[end:following]
        start = following
    return result


@dataclass(frozen=True)
class Command:
    """One command as a reader would type it."""

    text: str
    line: int
    # True when a "\" at the end of a line carries the command onto the next
    continued: bool = False
    # True when a comment beside it says it is for macOS or Linux
    unix_only: bool = False

    @property
    def segments(self) -> List[str]:
        """The separate commands in "a && b" or "a | b"."""
        segments, operators = split_operators(self.text)
        if set(operators) == {"&&"} and segments[-1].endswith("&"):
            last = segments[-1]
            # The final & backgrounds the chain, and is not an argument of its last command.
            if find_background_ampersand(last) == len(last) - 1:
                segments[-1] = last[:-1].rstrip()
        return [segment for segment in segments if segment]

    @property
    def operators(self) -> List[str]:
        return split_operators(self.text)[1]


def read_commands(block: Block) -> List[Command]:
    lines = block.lines
    first = next((text.strip() for _, text in lines if text.strip()), "")
    if first.startswith("#!"):
        return []  # the contents of a script file, not something to type

    has_prompts = any(_PROMPT.match(text) for _, text in lines)
    commands: List[Command] = []
    unix_comment = False
    heredoc_end = ""
    i = 0
    while i < len(lines):
        number, text = lines[i]
        i += 1
        if heredoc_end:
            if text.strip() == heredoc_end:
                heredoc_end = ""
            continue
        if not text.strip():
            unix_comment = False
            continue
        if text.lstrip().startswith("#"):
            unix_comment = is_unix_only(text)
            continue
        if has_prompts:
            if not _PROMPT.match(text):
                continue  # what the command printed
            text = _PROMPT.sub("", text)

        continued = False
        text = text.strip()
        while text.endswith("\\") and not text.endswith("\\\\") and i < len(lines):
            continued = True
            text = f"{text[:-1].rstrip()} {lines[i][1].strip()}"
            i += 1

        code, comment = split_comment(text)
        if _has_open_quote(code):
            for end in range(i, len(lines)):
                longer = "\n".join([text] + [later for _, later in lines[i : end + 1]])
                if not _has_open_quote(longer):
                    code, comment = split_comment(longer)
                    i = end + 1
                    break

        heredoc_end = _heredoc_end(code)
        commands.append(
            Command(
                text=code,
                line=number,
                continued=continued,
                unix_only=unix_comment or is_unix_only(comment),
            )
        )
    return commands
