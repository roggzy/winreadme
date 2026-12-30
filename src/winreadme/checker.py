"""Decide which code blocks to check, and run the rules on them."""

from dataclasses import dataclass
from typing import List, Tuple

from .labels import is_unix_only, is_windows_only, mentions_windows
from .markdown import Block, parse_blocks
from .powershell import read_assignment
from .rules import Match, Rule, load_rules
from .shell import Command, read_commands, split_comment, split_words

SHELL_LANGUAGES = {
    "bash", "sh", "shell", "zsh", "console", "terminal",
    "shell-session", "shellsession", "sh-session", "bash-session",
}  # fmt: skip
WINDOWS_LANGUAGES = {"powershell", "ps", "ps1", "pwsh", "posh", "bat", "batch", "cmd", "dos"}

# A block with no language is only checked when it starts with one of these.
COMMON_COMMANDS = {
    "bundle", "cargo", "cat", "cd", "chmod", "composer", "conda", "cp", "curl", "deno",
    "docker", "docker-compose", "export", "gem", "gh", "git", "go", "ls", "make", "mkdir",
    "mv", "node", "npm", "npx", "pip", "pip3", "pipx", "pnpm", "poetry", "python",
    "python3", "rm", "ruby", "source", "sudo", "touch", "uv", "wget", "yarn",
}  # fmt: skip

# Nobody expects these to work on Windows, so there is nothing to report.
UNIX_ONLY_COMMANDS = {
    "apk", "apt", "apt-get", "brew", "dnf", "dpkg", "pacman", "port", "rpm", "snap",
    "systemctl", "yum", "zypper",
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


def check_text(text: str, path: str = "README.md", disabled=()) -> List[Finding]:
    """Check one Markdown document. Rules named in disabled are skipped."""
    blocks = parse_blocks(text)
    rules = [rule for rule in load_rules() if rule.id not in disabled]
    findings = []
    for block in blocks:
        if _is_for_unix(block) or _has_windows_version(block, blocks):
            continue
        commands = read_commands(block)
        if not _is_shell(block, commands):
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
                findings.append(
                    Finding(
                        path=path,
                        line=command.line,
                        rule_id=rule.id,
                        message=rule.message,
                        found=match.found,
                        suggestion=_complete(rule, match, matches),
                        note=match.note,
                    )
                )
    return findings


def _complete(rule: Rule, match: Match, matches: List[Tuple[Rule, Match]]) -> str:
    """Include the other rules' fixes when a suggestion covers the whole command.

    Otherwise "a && source venv/bin/activate" would be split into two lines,
    with the second one still broken.
    """
    suggestion = match.suggestion
    if rule.whole_command:
        for other_rule, other in matches:
            if not other_rule.whole_command:
                suggestion = suggestion.replace(other.found, other.suggestion)
        suggestion = "\n".join(line for line in suggestion.splitlines() if line.strip())
    return suggestion


def _is_shell(block: Block, commands: List[Command]) -> bool:
    if block.language in SHELL_LANGUAGES:
        return True
    if block.language or not commands:
        return False
    words = split_words(commands[0].text)
    if not words:
        return False
    starts_with_variable = len(words) > 1 and words[1] != "=" and read_assignment(words[0])
    return words[0] in COMMON_COMMANDS or bool(starts_with_variable)


def _is_for_unix(block: Block) -> bool:
    return is_unix_only(block.lead_in) or any(is_unix_only(title) for _, title in block.headings)


def _is_for_windows(block: Block) -> bool:
    if block.language in WINDOWS_LANGUAGES or is_windows_only(block.lead_in):
        return True
    return bool(block.headings) and is_windows_only(block.headings[-1][1])


def _has_windows_version(block: Block, blocks: List[Block]) -> bool:
    """Look for Windows instructions in the block, right after it, or in its section."""
    if mentions_windows(block.follow_up) and "`" in block.follow_up:
        return True
    if any(mentions_windows(split_comment(line)[1]) for _, line in block.lines):
        return True
    depth = len(block.headings)
    return any(
        other is not block
        and other.headings[:depth] == block.headings
        and _is_for_windows(other)
        for other in blocks
    )


def _uses_unix_only_command(command: Command) -> bool:
    for segment in command.segments:
        words = [word for word in split_words(segment) if word != "sudo"]
        if words and words[0] in UNIX_ONLY_COMMANDS:
            return True
    return False
