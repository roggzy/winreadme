"""The ``winreadme`` command."""

import argparse
import codecs
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from . import __version__
from .checker import Finding, check_text
from .rules import load_rules

MARKDOWN_SUFFIXES = {".md", ".markdown", ".mdx"}
SKIPPED_FOLDERS = {"node_modules", "venv", "env", "vendor", "dist", "build", "site-packages"}


def _excluded(path: Path, excludes: List[Path]) -> bool:
    """True when path is one of the excluded files or sits inside an excluded folder."""
    resolved = path.resolve()
    for exclude in excludes:
        if resolved == exclude or exclude in resolved.parents:
            return True
    return False


def find_documents(path: Path, excludes: Optional[List[str]] = None) -> List[Path]:
    """Return the file itself, or every Markdown file in a folder."""
    skipped = [Path(name.replace("\\", "/")).resolve() for name in excludes or []]
    if path.is_file():
        return [] if _excluded(path, skipped) else [path]
    documents = []
    for folder, subfolders, files in os.walk(path):
        subfolders[:] = sorted(
            name
            for name in subfolders
            if name not in SKIPPED_FOLDERS
            and (name == ".github" or not name.startswith("."))
            and not _excluded(Path(folder, name), skipped)
        )
        documents += [
            Path(folder, name)
            for name in sorted(files)
            if Path(name).suffix.lower() in MARKDOWN_SUFFIXES
            and not _excluded(Path(folder, name), skipped)
        ]
    return documents


def read_text(data: bytes) -> str:
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8-sig", errors="replace")


def _escape_data(text: str) -> str:
    """Escape a workflow-command message the way GitHub asks."""
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_property(text: str) -> str:
    """Escape a workflow-command property, including commas and colons."""
    return _escape_data(text).replace(":", "%3A").replace(",", "%2C")


def format_github(finding: Finding) -> str:
    """One warning line that GitHub can show beside the problem."""
    path = _escape_property(finding.path)
    title = _escape_property(finding.rule_id)
    message = _escape_data(finding.message)
    return f"::warning file={path},line={finding.line},title={title}::{message}"


def format_finding(finding: Finding) -> str:
    def indent(label: str, text: str) -> str:
        first, *rest = text.splitlines() or [""]
        return "\n".join([f"  {label:<7}{first}"] + [f"{'':9}{line.strip()}" for line in rest])

    lines = [
        f"{finding.path}:{finding.line}  {finding.message}  [{finding.rule_id}]",
        indent("Found:", finding.found),
    ]
    if finding.suggestion:
        lines.append(indent("Try:", finding.suggestion))
    if finding.note:
        lines.append(indent("Note:", finding.note))
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    """Return 0 when all is well, 1 for problems found, 2 for a bad path or rule."""
    parser = argparse.ArgumentParser(
        prog="winreadme",
        description="Find README commands that break in Windows PowerShell.",
    )
    parser.add_argument("paths", nargs="*", default=["."], help="Markdown files or folders, or - to read from another command")
    parser.add_argument(
        "--format",
        choices=["text", "json", "github"],
        default="text",
        help="report format (default: text)",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATH",
        help="skip a file or folder; repeat the option to skip more than one",
    )
    parser.add_argument(
        "--disable",
        action="append",
        default=[],
        metavar="RULE",
        help="turn off a rule; use more than once for several rules",
    )
    parser.add_argument("--list-rules", action="store_true", help="show every rule and exit")
    parser.add_argument("--version", action="version", version=f"winreadme {__version__}")
    options = parser.parse_args(argv)

    known = {rule.id for rule in load_rules()}
    unknown = [name for name in options.disable if name not in known]
    if unknown:
        names = ", ".join(f'"{name}"' for name in unknown)
        print(f"winreadme: unknown rule {names}", file=sys.stderr)
        return 2

    # Never crash on an emoji in an old Windows terminal.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    if options.list_rules:
        for rule in load_rules():
            print(f"{rule.id:<20}{rule.message}")
        return 0

    documents: List[Path] = []
    seen_documents = set()
    for name in options.paths:
        if name == "-":
            continue
        path = Path(name)
        if not path.exists():
            print(f"winreadme: can't find {name}", file=sys.stderr)
            return 2
        for document in find_documents(path, options.exclude):
            resolved = document.resolve()
            if resolved in seen_documents:
                continue
            seen_documents.add(resolved)
            documents.append(document)
    from_command = "-" in options.paths
    if not documents and not from_command:
        print("winreadme: no Markdown files found", file=sys.stderr)
        return 2

    findings: List[Finding] = []
    for document in documents:
        findings += check_text(
            read_text(document.read_bytes()), str(document), options.disable
        )
    if from_command:
        findings += check_text(
            read_text(sys.stdin.buffer.read()), "<stdin>", options.disable
        )

    if options.format == "json":
        print(json.dumps([asdict(finding) for finding in findings]))
        return 1 if findings else 0

    if options.format == "github":
        for finding in findings:
            print(format_github(finding))
        return 1 if findings else 0

    for finding in findings:
        print(format_finding(finding) + "\n")
    checked = len(documents) + from_command
    files = f"{checked} file" + ("" if checked == 1 else "s")
    if findings:
        problems = f"{len(findings)} problem" + ("" if len(findings) == 1 else "s")
        print(f"Found {problems} in {files}.")
        return 1
    print(f"No Windows problems found in {files}.")
    return 0
