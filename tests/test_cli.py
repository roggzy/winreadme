"""The command people run."""

import codecs
import io
import json
from pathlib import Path

import pytest

from winreadme.checker import Finding
from winreadme.cli import format_github, main
from winreadme.rules import load_rules


def write(folder, name, text):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path

@pytest.mark.parametrize(
    "encoding, bom",
    [
        ("utf-8", b""),
        ("utf-8", codecs.BOM_UTF8),
        ("utf-16-le", codecs.BOM_UTF16_LE),
        ("utf-16-be", codecs.BOM_UTF16_BE),
    ],
)
def test_markdown_encodings(tmp_path, capsys, encoding, bom):
    path = tmp_path / "README.md"
    text = "```bash\r\ntouch a.txt\r\n```\r\n"
    path.write_bytes(bom + text.encode(encoding))

    assert main([str(path)]) == 1
    output = capsys.readouterr().out
    assert f"{path}:2  " in output
    assert "[touch]" in output


def test_reports_problems(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nexport KEY=abc\n```\n")
    assert main([str(path)]) == 1
    output = capsys.readouterr().out
    assert f"{path}:2  " in output
    assert "  Found: export KEY=abc\n" in output
    assert '  Try:   $env:KEY = "abc"\n' in output
    assert "Found 1 problem in 1 file." in output


def test_json_report(tmp_path, capsys):
    path = write(tmp_path, "指南.md", "```bash\ncd app && ls\n```\n")
    assert main(["--format", "json", str(path)]) == 1
    output = capsys.readouterr()
    assert output.err == ""
    assert json.loads(output.out) == [
        {
            "path": str(path),
            "line": 2,
            "rule_id": "and-operator",
            "message": '"&&" doesn\'t work in Windows PowerShell 5.1',
            "found": "cd app && ls",
            "suggestion": "cd app\nls",
            "note": "Run each command on its own line",
        }
    ]


def test_json_clean_file(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nnpm start\n```\n")
    assert main(["--format", "json", str(path)]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_github_report(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nexport KEY=abc\n```\n")
    assert main(["--format", "github", str(path)]) == 1
    output = capsys.readouterr()
    assert output.err == ""
    name = str(path).replace(":", "%3A")  # the colon in C:\ on Windows
    assert output.out == (
        f'::warning file={name},line=2,title=export::"export" doesn\'t work in PowerShell\n'
    )


def test_github_escapes_special_characters(tmp_path, capsys):
    path = write(tmp_path, "a,b%.md", "```bash\nexport KEY=abc\n```\n")
    assert main(["--format", "github", str(path)]) == 1
    line = capsys.readouterr().out.strip()
    name = str(path).replace("%", "%25").replace(",", "%2C").replace(":", "%3A")
    assert f"file={name}," in line
    assert line.endswith('::"export" doesn\'t work in PowerShell')


def test_github_escapes_line_breaks():
    finding = Finding("README.md", 4, "and-operator", "one\ntwo\rthree%", "x", "")
    assert format_github(finding) == (
        "::warning file=README.md,line=4,title=and-operator::one%0Atwo%0Dthree%25"
    )


def test_github_clean_file(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nnpm start\n```\n")
    assert main(["--format", "github", str(path)]) == 0
    assert capsys.readouterr().out == ""


def test_github_missing_path(tmp_path, capsys):
    assert main(["--format", "github", str(tmp_path / "missing.md")]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "can't find" in output.err


def test_json_missing_path(tmp_path, capsys):
    assert main(["--format", "json", str(tmp_path / "missing.md")]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "can't find" in output.err


def test_lines_up_longer_suggestions(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\ncd app && ls\n```\n")
    main([str(path)])
    assert "  Try:   cd app\n         ls\n" in capsys.readouterr().out


def test_shows_advice_without_a_suggestion(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nchmod +x run.sh\n```\n")
    main([str(path)])
    output = capsys.readouterr().out
    assert "  Note:  Skip this step" in output
    assert "Try:" not in output


def test_clean_file(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nnpm start\n```\n")
    assert main([str(path)]) == 0
    assert "No Windows problems found in 1 file." in capsys.readouterr().out


def test_searches_folders_but_not_dependencies(tmp_path, capsys):
    write(tmp_path, "docs/guide.md", "```bash\ntouch a\n```\n")
    write(tmp_path, "node_modules/x/README.md", "```bash\ntouch b\n```\n")
    write(tmp_path, "notes.txt", "```bash\ntouch c\n```\n")
    assert main([str(tmp_path)]) == 1
    assert "Found 1 problem in 1 file." in capsys.readouterr().out


def test_searches_mdx_files_in_a_folder(tmp_path, capsys):
    write(tmp_path, "docs/guide.mdx", "```bash\ntouch a\n```\n")
    write(tmp_path, "docs/page.MDX", "```bash\nnpm start\n```\n")
    write(tmp_path, "notes.txt", "```bash\ntouch c\n```\n")
    assert main([str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert "guide.mdx:2" in output
    assert "Found 1 problem in 2 files." in output


def test_deduplicates_documents_and_preserves_order(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    first = "docs/first.md"
    second = "docs/second.md"
    write(tmp_path, first, "```bash\ntouch first\n```\n")
    write(tmp_path, second, "```bash\ntouch second\n```\n")

    assert main([second, "docs", first]) == 1

    output = capsys.readouterr().out
    first_display = str(Path(first))
    second_display = str(Path(second))
    assert output.count(f"{first_display}:2  ") == 1
    assert output.count(f"{second_display}:2  ") == 1
    assert output.index(f"{second_display}:2") < output.index(f"{first_display}:2")
    assert "Found 2 problems in 2 files." in output


def test_checks_github_but_skips_other_hidden_folders(tmp_path, capsys):
    text = "```bash\ntouch a\n```\n"
    path = write(tmp_path, ".github/CONTRIBUTING.md", text)
    for folder in (".git", ".venv", ".github-backup", ".github/.cache"):
        write(tmp_path, f"{folder}/README.md", text)

    assert main([str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert f"{path}:2  " in output
    assert "Found 1 problem in 1 file." in output


def test_exclude_skips_files_and_folders(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write(tmp_path, "README.md", "```bash\nnpm start\n```\n")
    write(tmp_path, "CHANGELOG.md", "```bash\ntouch a\n```\n")
    write(tmp_path, "docs/old/guide.md", "```bash\ntouch b\n```\n")
    write(tmp_path, "docs/new.md", "```bash\ntouch c\n```\n")
    assert main([".", "--exclude", "CHANGELOG.md", "--exclude", "docs/old"]) == 1
    output = capsys.readouterr().out
    assert "docs/new.md" in output or "docs\\new.md" in output
    assert "CHANGELOG.md" not in output
    assert "guide.md" not in output
    assert "Found 1 problem in 2 files." in output


def test_exclude_accepts_windows_separators(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write(tmp_path, "README.md", "```bash\nnpm start\n```\n")
    write(tmp_path, "docs/old/guide.md", "```bash\ntouch b\n```\n")
    assert main([".", "--exclude", "docs\\old"]) == 0
    assert "No Windows problems found in 1 file." in capsys.readouterr().out


def send(monkeypatch, data):
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(data)))


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_reads_from_another_command(monkeypatch, capsys, encoding):
    send(monkeypatch, "# Caf\u00e9\n\n```bash\nexport KEY=abc\n```\n".encode(encoding))
    assert main(["-"]) == 1
    output = capsys.readouterr().out
    assert output.startswith("<stdin>:4  ")
    assert "Found 1 problem in 1 file." in output


def test_reads_from_another_command_as_json(monkeypatch, capsys):
    send(monkeypatch, b"```bash\nexport KEY=abc\n```\n")
    assert main(["-", "--format", "json"]) == 1
    (report,) = json.loads(capsys.readouterr().out)
    assert (report["path"], report["line"]) == ("<stdin>", 2)


def test_reads_files_and_another_command(tmp_path, monkeypatch, capsys):
    (tmp_path / "a.md").write_text("Hello\n")
    send(monkeypatch, b"Nothing to type here.\n")
    assert main([str(tmp_path), "-"]) == 0
    assert "No Windows problems found in 2 files." in capsys.readouterr().out


def test_missing_path(tmp_path, capsys):
    assert main([str(tmp_path / "nope.md")]) == 2
    assert "can't find" in capsys.readouterr().err


def test_folder_without_markdown(tmp_path, capsys):
    assert main([str(tmp_path)]) == 2
    assert "no Markdown files" in capsys.readouterr().err


def test_disable_turns_off_one_rule(tmp_path, capsys):
    path = write(
        tmp_path,
        "README.md",
        "```bash\nnpm install && npm start\nsudo npm install -g app\n```\n",
    )
    assert main(["--disable", "and-operator", str(path)]) == 1
    output = capsys.readouterr().out
    assert "[sudo]" in output
    assert "[and-operator]" not in output
    assert "Found 1 problem in 1 file." in output


def test_disable_can_be_used_more_than_once(tmp_path, capsys):
    path = write(
        tmp_path,
        "README.md",
        "```bash\nnpm install && npm start\nsudo npm install -g app\n```\n",
    )
    assert main(["--disable", "and-operator", "--disable", "sudo", str(path)]) == 0
    assert "No Windows problems found in 1 file." in capsys.readouterr().out


def test_unknown_disabled_rule(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nexport KEY=abc\n```\n")
    assert main(["--disable", "not-a-rule", str(path)]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert 'unknown rule "not-a-rule"' in output.err


def test_list_rules(capsys):
    assert main(["--list-rules"]) == 0
    output = capsys.readouterr().out
    assert len(output.splitlines()) == len(load_rules()) >= 10


def test_rule_ids_are_unique():
    ids = [rule.id for rule in load_rules()]
    assert len(ids) == len(set(ids))
