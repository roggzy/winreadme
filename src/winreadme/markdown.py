"""Find the code blocks in a Markdown document, and the text around them."""

import re
from dataclasses import dataclass, field
from html import unescape
from typing import List, Optional, Tuple

_FENCE = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?(`{3,}|~{3,})\s*(.*)$")
_HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_SETEXT = re.compile(r"^ {0,3}(=+|-+)\s*$")
_DIVIDER = re.compile(r"^ {0,3}([-*_])(?:\s*\1){2,}\s*$")
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
_IGNORE = re.compile(
    r"(?:<!--\s*winreadme:\s*ignore\b([\w\s,-]*?)\s*-->"
    r"|\{\s*/\*\s*winreadme:\s*ignore\b([\w\s,-]*?)\s*\*/\s*\})",
    re.IGNORECASE,
)
_QUOTE = re.compile(r"^ {0,3}> ?")


@dataclass
class Block:
    """One fenced, indented, or HTML code block."""

    language: str
    # (line number in the document, text) for each line inside the block
    lines: List[Tuple[int, str]] = field(default_factory=list)
    # (line number, title) for each heading the block sits under, outermost first
    headings: Tuple[Tuple[int, str], ...] = ()
    # The closest text before and after the block, under the same heading
    lead_in: str = ""
    follow_up: str = ""
    # None: nothing ignored. Empty: every rule ignored. Otherwise: rule ids.
    ignored: Optional[frozenset] = None

    def ignores(self, rule_id: str) -> bool:
        return self.ignored is not None and (not self.ignored or rule_id in self.ignored)


def _language(info: str) -> str:
    """Read "bash" out of "bash", "bash title=x", "{.bash}" and "bash,ignore"."""
    match = re.match(r"\{?\s*\.?([\w+#-]+)", info)
    return match.group(1).lower() if match else ""


def _unquote(line: str) -> Tuple[str, bool]:
    """Remove leading quote markers, and say whether the line was quoted."""
    quoted = False
    while True:
        match = _QUOTE.match(line)
        if match is None:
            return line, quoted
        line = line[match.end() :]
        quoted = True


_PRE = re.compile(r"^ {0,3}<pre(?:\s[^>]*)?>", re.I)
_END_PRE = re.compile(r"</pre\s*>", re.I)
_CODE = re.compile(r"^\s*<code(?:\s[^>]*)?>", re.I)
_CLASS = re.compile(r"""\sclass\s*=\s*(["'])(.*?)\1""", re.I)


def _html_language(tag: str) -> str:
    classes = _CLASS.search(tag)
    if classes:
        for name in classes.group(2).lower().split():
            if name.startswith("language-"):
                return name.removeprefix("language-")
    return ""


def _read_pre(block: Block, lines: List[str], index: int, quoted: bool) -> int:
    """Read a pre block starting at index and return the next Markdown line."""
    first = index
    while index < len(lines):
        line = lines[index]
        if quoted:
            line, still_quoted = _unquote(line)
            if not still_quoted:
                break
        if index == first:
            opening = _PRE.match(line)
            assert opening is not None
            block.language = _html_language(opening.group())
            line = line[opening.end():]
        index += 1
        end = _END_PRE.search(line)
        if end:
            line = line[:end.start()]
        if not block.lines:
            code = _CODE.match(line)
            if code:
                block.language = _html_language(code.group()) or block.language
                line = line[code.end():]
        line = re.sub(r"</code\s*>\s*$", "", line, flags=re.I)
        if line.strip():
            block.lines.append((index, unescape(line)))
        if end:
            break
    return index


def _strip_indent(line: str) -> Optional[str]:
    """Remove four columns of leading spaces or tabs, or return None."""
    columns = 0
    for pos, char in enumerate(line):
        if char == " ":
            columns += 1
        elif char == "\t":
            columns += 4 - (columns % 4)
        else:
            return None
        if columns >= 4:
            return " " * (columns - 4) + line[pos + 1 :]
    return None


def _read_indented(block: Block, lines: List[str], index: int, quoted: bool) -> int:
    """Read a four-space indented code block starting at index."""
    pending_blanks: List[Tuple[int, str]] = []
    while index < len(lines):
        line = lines[index]
        if quoted:
            line, still_quoted = _unquote(line)
            if not still_quoted:
                break
        if not line.strip():
            # Keep a blank line only when another indented line follows it.
            dedented = _strip_indent(line)
            pending_blanks.append((index + 1, dedented if dedented is not None else ""))
            index += 1
            continue
        dedented = _strip_indent(line)
        if dedented is None:
            break
        block.lines.extend(pending_blanks)
        pending_blanks.clear()
        block.lines.append((index + 1, dedented))
        index += 1
    return index


def _start_block(
    language: str,
    headings: List[Tuple[int, int, str]],
    prose: List[str],
) -> Block:
    ignored = None
    if prose:
        directive = _IGNORE.search(prose[-1])
        if directive:
            names = directive.group(1) if directive.group(1) is not None else directive.group(2)
            ignored = frozenset(re.findall(r"[\w-]+", names or ""))
            prose.pop()
    return Block(
        language=language,
        headings=tuple((at, title) for _, at, title in headings),
        lead_in=prose[-1] if prose else "",
        ignored=ignored,
    )


def parse_blocks(text: str) -> List[Block]:
    blocks: List[Block] = []
    headings: List[Tuple[int, int, str]] = []  # (level, line number, title)
    prose: List[str] = []  # text lines since the last heading or block
    last_prose_number = 0
    in_list = prose_quoted = False  # where the paragraph being read began
    block: Optional[Block] = None  # the block being read
    fence = ""
    quoted_block = False  # True when the open block started inside a quote
    waiting: Optional[Block] = None  # a finished block still missing its follow_up

    lines = text.splitlines()
    index = 0
    if lines and lines[0].strip() == "---":
        for closing in range(1, len(lines)):
            if lines[closing].strip() in ("---", "..."):
                index = closing + 1
                break
    while index < len(lines):
        number = index + 1
        line = lines[index]
        index += 1
        if block is not None:
            if quoted_block:
                line, still_quoted = _unquote(line)
                if not still_quoted:
                    # The quote ended, so the block ends even without a closing fence.
                    waiting, block, quoted_block = block, None, False
                    index -= 1
                    continue
            stripped = line.strip()
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                waiting, block, quoted_block = block, None, False
            else:
                block.lines.append((number, line))
            continue

        line, quoted = _unquote(line)
        goes_on = bool(prose) and last_prose_number == number - 1
        continues_prose = goes_on and quoted == prose_quoted
        in_current_list = in_list and quoted == prose_quoted
        indented = _strip_indent(line)
        if (
            indented is not None
            and indented.strip()
            and not continues_prose
            and not in_current_list
            and not _LIST_ITEM.match(line)
        ):
            block = _start_block("", headings, prose)
            blocks.append(block)
            prose, waiting = [], None
            index = _read_indented(block, lines, index - 1, quoted)
            waiting, block = block, None
            continue
        opening = _FENCE.match(line)
        # Text such as ```code``` on one line is not the start of a block.
        if opening and (opening.group(1)[0] == "`" and "`" in opening.group(2)):
            opening = None
        if opening or _PRE.match(line):
            block = _start_block(
                _language(opening.group(2)) if opening else "",
                headings,
                prose,
            )
            blocks.append(block)
            prose, waiting = [], None
            if opening:
                fence = opening.group(1)
                quoted_block = quoted
            else:
                index = _read_pre(block, lines, index - 1, quoted)
                waiting, block = block, None
            continue
        heading = _HEADING.match(line)
        setext = _SETEXT.match(line)
        if setext and goes_on and not in_list and quoted == prose_quoted:
            level = 1 if setext.group(1).startswith("=") else 2
            headings = [h for h in headings if h[0] < level]
            headings.append((level, number - 1, prose[-1]))
            prose, waiting = [], None
        elif heading:
            level = len(heading.group(1))
            headings = [h for h in headings if h[0] < level]
            headings.append((level, number, heading.group(2)))
            prose, waiting = [], None
            in_list = False
        elif line.strip():
            divider = _DIVIDER.match(line)
            if divider:
                in_list = False
            elif _LIST_ITEM.match(line):
                in_list, prose_quoted = True, quoted
            elif not goes_on:
                # An indented paragraph after a list item still belongs to it.
                in_list, prose_quoted = in_list and line[:2].isspace(), quoted
            prose.append(line.strip())
            last_prose_number = 0 if divider else number
            if waiting is not None:
                waiting.follow_up = line.strip()
                waiting = None

    return blocks
