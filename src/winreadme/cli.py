"""The ``winreadme`` command."""

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from . import __version__
from .checker import Finding, check_text
from .rules import load_rules

MARKDOWN_SUFFIXES = {".md", ".markdown"}
SKIPPED_FOLDERS = {"node_modules", "venv", "env", "vendor", "dist", "build", "site-packages"}


def find_documents(path: Path) -> List[Path]:
    """Return the file itself, or every Markdown file in a folder."""
    if path.is_file():
        return [path]
    documents = []
    for folder, subfolders, files in os.walk(path):
        subfolders[:] = sorted(
            name for name in subfolders if name not in SKIPPED_FOLDERS and not name.startswith(".")
        )
        documents += [
            Path(folder, name)
            for name in sorted(files)
            if Path(name).suffix.lower() in MARKDOWN_SUFFIXES
        ]
    return documents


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
    parser.add_argument("paths", nargs="*", default=["."], help="Markdown files or folders")
    parser.add_argument(
        "--format", choices=["text", "json"], default="text", help="report format (default: text)"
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
    for name in options.paths:
        path = Path(name)
        if not path.exists():
            print(f"winreadme: can't find {name}", file=sys.stderr)
            return 2
        documents += find_documents(path)
    if not documents:
        print("winreadme: no Markdown files found", file=sys.stderr)
        return 2

    findings: List[Finding] = []
    for document in documents:
        text = document.read_text(encoding="utf-8-sig", errors="replace")
        findings += check_text(text, str(document), options.disable)

    if options.format == "json":
        print(json.dumps([asdict(finding) for finding in findings]))
        return 1 if findings else 0

    for finding in findings:
        print(format_finding(finding) + "\n")
    files = f"{len(documents)} file" + ("" if len(documents) == 1 else "s")
    if findings:
        problems = f"{len(findings)} problem" + ("" if len(findings) == 1 else "s")
        print(f"Found {problems} in {files}.")
        return 1
    print(f"No Windows problems found in {files}.")
    return 0
