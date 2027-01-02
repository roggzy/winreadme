"""The command people run."""

import codecs
import io
import json
from pathlib import Path

import pytest

from winreadme.cli import main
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


@pytest.mark.parametrize(
    "intro, comment_line",
    [
        ("# Setup", 2),
        ("# App\n- Tested on Linux\n---", 4),
        ("# App\n> Tested on Linux\n---", 4),
    ],
    ids=["plain", "list-divider", "quote-divider"],
)
def test_unknown_ignore_warns_on_comment_line_without_changing_json(
    tmp_path, capsys, intro, comment_line
):
    path = write(tmp_path, "README.md", (
        f"{intro}\n<!-- winreadme: ignore tuch, export -->\n\n"
        "```sh\nexport X=1\ntouch a.txt\n```\n"
    ))
    assert main(["--format", "json", str(path)]) == 1
    output = capsys.readouterr()
    assert output.err.splitlines() == [
        f"{path}:{comment_line}: unknown rule 'tuch' in winreadme: ignore"
    ]
    (finding,) = json.loads(output.out)
    assert (finding["rule_id"], finding["line"]) == ("touch", comment_line + 4)


def test_unknown_ignore_in_stdin_is_only_a_warning(monkeypatch, capsys):
    send(monkeypatch, b"# Setup\n{/* winreadme: ignore unknowwn */}\n")
    assert main(["-", "--format", "json"]) == 0
    output = capsys.readouterr()
    assert json.loads(output.out) == []
    assert output.err.strip() == "<stdin>:2: unknown rule 'unknowwn' in winreadme: ignore"


def test_valid_blank_and_example_ignores_stay_quiet(tmp_path, capsys):
    path = write(tmp_path, "guide.mdx", (
        "{/* winreadme: ignore touch */}\n```sh\ntouch a\n```\n"
        "<!-- winreadme: ignore -->\n<pre>touch b</pre>\n"
        "```markdown\n<!-- winreadme: ignore tuch -->\n```\n"
        "Example: `<!-- winreadme: ignore tuch -->`.\n"
    ))
    assert main([str(path)]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert "No Windows problems found" in output.out


def test_json_clean_file(tmp_path, capsys):
    path = write(tmp_path, "README.md", "```bash\nnpm start\n```\n")
    assert main(["--format", "json", str(path)]) == 0
    assert json.loads(capsys.readouterr().out) == []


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


def test_list_rules(capsys):
    assert main(["--list-rules"]) == 0
    output = capsys.readouterr().out
    assert len(output.splitlines()) == len(load_rules()) >= 10


def test_rule_ids_are_unique():
    ids = [rule.id for rule in load_rules()]
    assert len(ids) == len(set(ids))
