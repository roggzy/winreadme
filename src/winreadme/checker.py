"""Decide which code blocks to check, and run the rules on them."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .labels import is_unix_only, is_windows_only, mentions_windows
from .markdown import Block, parse_blocks
from .powershell import read_assignment
from .rules import Match, Rule, load_rules
from .shell import Command, read_commands, replace_commands, split_comment, split_words

SHELL_LANGUAGES = {
    "bash", "sh", "shell", "zsh", "fish", "ksh", "console", "terminal",
    "shell-session", "shellsession", "shell-script", "shellscript",
    "sh-session", "bash-session",
}  # fmt: skip
WINDOWS_LANGUAGES = {"powershell", "ps", "ps1", "pwsh", "posh", "bat", "batch", "cmd", "dos"}

# These commands help identify shell blocks with no language or prompt.
COMMON_COMMANDS = {
    "bun", "bundle", "cargo", "cat", "cd", "chmod", "composer", "conda", "cp", "curl",
    "deno", "docker", "docker-compose", "dotnet", "echo", "export", "gem", "gh", "git",
    "go", "hatch", "kubectl", "ls", "make", "mkdir", "mv", "node", "npm", "npx",
    "pip", "pip3", "pipx", "pnpm", "poetry", "python", "python3", "rm", "ruby",
    "source", "sudo", "terraform", "touch", "uv", "wget", "yarn",
}  # fmt: skip

# Nobody expects these to work on Windows, so there is nothing to report.
UNIX_ONLY_COMMANDS = {
    "apk", "apt", "apt-get", "brew", "dnf", "dpkg", "pacman", "port", "rpm", "snap",
    "systemctl", "yum", "zypper",
}  # fmt: skip

# The word after these options of sudo is a value, as in "sudo -u root apt-get update".
SUDO_OPTIONS_WITH_VALUE = {
    "-C", "-D", "-g", "-h", "-p", "-R", "-r", "-T", "-t", "-U", "-u",
    "--chdir", "--chroot", "--close-from", "--command-timeout", "--group", "--host",
    "--other-user", "--prompt", "--role", "--type", "--user",
}  # fmt: skip


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule_id: str
    message: str
    found: str
    suggestion: str
    note: str = ""


def check_text(
    text: str, path: str = "README.md", *, warnings: Optional[List[str]] = None
) -> List[Finding]:
    """Check one Markdown document, optionally collecting ignore warnings separately."""
    ignore_comments: Dict[int, frozenset] = {}
    blocks = parse_blocks(text, ignore_comments=ignore_comments if warnings is not None else None)
    rules = load_rules()
    if warnings is not None and ignore_comments:
        known = {rule.id for rule in rules}
        for line, names in ignore_comments.items():
            for name in sorted(names - known):
                warnings.append(f"{path}:{line}: unknown rule '{name}' in winreadme: ignore")
    findings = []
    for block in blocks:
        if _is_for_unix(block) or _has_windows_version(block, blocks):
            continue
        commands = read_commands(block)
        if not _is_shell(block, commands) or _lists_settings(block, commands):
            continue
        for command in commands:
            if command.unix_only or _uses_unix_only_command(command):
                continue
            matches = [
                (rule, match)
                for rule in rules
                if not block.ignores(rule.id)
                for match in rule.check(command)
            ]
            for rule, match in matches:
                suggestion, note = _complete(rule, match, matches)
                findings.append(
                    Finding(
                        path=path,
                        line=command.line,
                        rule_id=rule.id,
                        message=rule.message,
                        found=match.found,
                        suggestion=suggestion,
                        note=note,
                    )
                )
    return findings


def _complete(rule: Rule, match: Match, matches: List[Tuple[Rule, Match]]) -> Tuple[str, str]:
    """Include the other rules' fixes when a suggestion covers the whole command.

    Otherwise "a && source venv/bin/activate" would be split into two lines,
    with the second one still broken. A step without a replacement stays in the
    suggestion, and the note says that it needs a change too.
    """
    suggestion, note = match.suggestion, match.note
    if not rule.whole_command or not suggestion:
        return suggestion, note
    if rule.id == "or-operator":
        return _complete_or(suggestion, note, matches)
    fixes: Dict[str, str] = {}
    for other_rule, other in matches:
        if other_rule.whole_command:
            continue
        if other.suggestion or other.skip:
            fixes.setdefault(other.found, other.suggestion)
        elif other.found in suggestion and other.found not in fixes:
            advice = f'Change "{other.found}" too, see {other_rule.id}'
            note = f"{note}\n{advice}" if note else advice
    suggestion = replace_commands(suggestion, fixes)
    suggestion = "\n".join(line for line in suggestion.splitlines() if line.strip())
    return suggestion, note


def _complete_or(
    suggestion: str, note: str, matches: List[Tuple[Rule, Match]]
) -> Tuple[str, str]:
    """Complete a "||" suggestion, whose fallback steps sit inside guards.

    Every step in a "||" chain matters: a step with no executable replacement
    must not be silently dropped, so there is no suggestion at all then. The
    "&&" rule keeps its convention of dropping steps Windows does not need.
    """
    lines = suggestion.splitlines()
    for other_rule, other in matches:
        if other_rule.whole_command:
            continue
        if not other.suggestion:
            advice = (
                "One step has no Windows equivalent, so there is no "
                "automatic suggestion"
            )
            return "", f"{note}\n{advice}" if note else advice
        # Only replace a whole segment: the same text inside quotes is
        # the reader's data, not a command to rewrite.
        replaced = []
        for line in lines:
            guard = f"if (-not $?) {{ {other.found} }}"
            if line == other.found:
                replaced.extend(other.suggestion.splitlines())
            elif line == guard:
                if "\n" in other.suggestion:
                    return "", note
                replaced.append(f"if (-not $?) {{ {other.suggestion} }}")
            else:
                replaced.append(line)
        lines = replaced
    lines = [line for line in lines if line.strip()]
    # A fallback guard needs the command before it. If that command has
    # no Windows equivalent and was dropped, there is nothing safe to
    # suggest for the whole command.
    if lines and lines[0].startswith("if (-not $?)"):
        return "", note
    return "\n".join(lines), note


def _is_shell(block: Block, commands: List[Command]) -> bool:
    if block.language in SHELL_LANGUAGES:
        return True
    if block.language or not commands:
        return False
    # read_commands strips prompts, so look for them in the original lines.
    if any(text.lstrip().startswith("$ ") for _, text in block.lines):
        return True
    words = split_words(commands[0].text)
    if not words:
        return False
    starts_with_variable = len(words) > 1 and words[1] != "=" and read_assignment(words[0])
    return words[0] in COMMON_COMMANDS or bool(starts_with_variable)


def _lists_settings(block: Block, commands: List[Command]) -> bool:
    """Recognize the contents of a .env file, which nobody types into a terminal."""
    if not all(read_assignment(word) for c in commands for word in split_words(c.text)):
        return False
    return len(commands) > 1 or ".env" in block.lead_in


def _is_for_unix(block: Block) -> bool:
    return is_unix_only(block.lead_in) or any(is_unix_only(title) for _, title in block.headings)


def _is_for_windows(block: Block) -> bool:
    if block.language in WINDOWS_LANGUAGES or is_windows_only(block.lead_in):
        return True
    return bool(block.headings) and is_windows_only(block.headings[-1][1])


def _same_section(block: Block, other: Block) -> bool:
    depth = len(block.headings)
    return other.headings[:depth] == block.headings


def _has_windows_version(block: Block, blocks: List[Block]) -> bool:
    """Look for Windows instructions that belong to this block.

    A comment inside the block, or a following sentence with a Windows command,
    replaces this block. A Windows block counts only when it is the block right
    before or after this one, in the same section. A Windows note in some other
    block belongs to that other block.
    """
    if mentions_windows(block.follow_up) and "`" in block.follow_up:
        return True
    if any(mentions_windows(split_comment(line)[1]) for _, line in block.lines):
        return True
    index = blocks.index(block)
    neighbors = []
    if index > 0:
        neighbors.append(blocks[index - 1])
    if index + 1 < len(blocks):
        neighbors.append(blocks[index + 1])
    return any(_same_section(block, other) and _is_for_windows(other) for other in neighbors)


def _uses_unix_only_command(command: Command) -> bool:
    for segment in command.segments:
        if _program(split_words(segment)) in UNIX_ONLY_COMMANDS:
            return True
    return False


def _program(words: List[str]) -> str:
    """Find "apt-get" in "sudo -E NAME=value apt-get update"."""
    rest = iter(words)
    after_sudo = False
    for word in rest:
        if word == "sudo":
            after_sudo = True
        elif after_sudo and word.startswith("-"):
            if word in SUDO_OPTIONS_WITH_VALUE:
                next(rest, None)
        elif not read_assignment(word):
            return word
    return ""
