"""Check our claims against the real Windows PowerShell 5.1.

Each case is a harmless command. The original must fail and our suggestion must
work. These tests are skipped on macOS and Linux.
"""

import codecs
import json
import os
import shutil
import subprocess
import sys

import pytest
from helpers import suggestions

POWERSHELL = shutil.which("powershell.exe")
pytestmark = pytest.mark.skipif(not POWERSHELL, reason="needs Windows PowerShell")


def clean_environment():
    """Use only what comes with Windows.

    Git or other tools may have added a "touch" command, and PowerShell 7 passes
    on settings that break the older PowerShell.
    """
    windows = os.environ["SYSTEMROOT"]
    environment = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    environment["PATH"] = f"{windows}\\System32;{windows}"
    return environment


def run(command, folder):
    # Stop at the first error, so that a failure shows up in the exit code.
    script = f"$ErrorActionPreference = 'Stop'\n{command}"
    return subprocess.run(
        # PCs may block scripts by default. That setting is not what we test here.
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
        check=False,  # The original command is expected to fail.
        cwd=folder,
        env=clean_environment(),
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
    )


@pytest.mark.parametrize(
    "rule_id, command, proof, expected",
    [
        ("dev-null", "echo hello > /dev/null", "echo done", "done"),
        ("dev-null", "echo hello 2>/dev/null", "", "hello"),
        ("export", "export KEY=abc", "$env:KEY", "abc"),
        ("export", "export GOPATH=~/go", '$env:GOPATH -eq "$HOME/go"', "True"),
        ("export", 'export PATH="$PATH:/extra"', "$env:PATH.EndsWith(';/extra')", "True"),
        ("export", 'export URL="$KEY:80"', "$env:URL", ":80"),
        ("set-variable", "KEY=abc", "$env:KEY", "abc"),
        ("inline-variable", "KEY=abc cmd /c echo hello", "$env:KEY", "hello\nabc"),
        ("if-block", "if [ -f old.txt ]; then echo yes; fi", "", "yes"),
        ("and-operator", "echo one && echo two", "", "one\ntwo"),
        ("or-operator", "cmd /c exit 1 || echo fallback", "", "fallback"),
        ("rm-force", "rm -rf old1 old2", "Test-Path old1, old2", "False\nFalse"),
        ("rm-force", "rm -rf {old1,old2}", "Test-Path old1, old2", "False\nFalse"),
        ("rm-force", "rm -f old.txt", "Test-Path old.txt", "False"),
        ("mkdir-several", "mkdir -p new1 new2/sub", "Test-Path new1, new2/sub", "True\nTrue"),
        ("mkdir-braces", "mkdir -p src/{api,web}", "Test-Path src/api, src/web", "True\nTrue"),
        ("cp-several", "cp c.txt d.txt backup", "Test-Path backup/c.txt, backup/d.txt", "True\nTrue"),
        ("cp-several", "cp -r one two backup", "Test-Path backup/one, backup/two", "True\nTrue"),
        ("touch", "touch {a,b}.txt", "Test-Path a.txt, b.txt -PathType Leaf", "True\nTrue"),
        ("touch", "touch a.txt b.txt", "Test-Path a.txt, b.txt -PathType Leaf", "True\nTrue"),
        ("unset", "unset KEY", "-not (Test-Path Env:KEY)", "True"),
        ("basename-dirname", "basename docs/guide.md", "", "guide.md"),
        ("basename-dirname", "dirname docs/guide.md", "", "docs"),
        ("realpath", "realpath old.txt", "", "old.txt"),
        ("realpath", "readlink -f old.txt", "", "old.txt"),
        ("input-redirect", "findstr hello < names.txt", "", "hello"),
        ("input-redirect", "findstr hello < names.txt 2>errors.log", "", "hello"),
        ("input-redirect", "findstr hello < names.txt 2>&1", "", "hello"),
        ("activate-venv", 'source "my env/bin/activate"', "", "activated"),
        ("activate-venv", "source venv/bin/activate", "", "activated"),
        ("activate-venv", "source bin/activate", "", "activated"),
        ("activate-venv", "source venv/bin/activate.fish", "", "activated"),
    ],
)
def test_suggestion_works_where_the_original_fails(tmp_path, rule_id, command, proof, expected):
    (tmp_path / "old1").mkdir()
    (tmp_path / "old2").mkdir()
    (tmp_path / "old.txt").touch()
    (tmp_path / "c.txt").write_text("c")
    (tmp_path / "d.txt").write_text("d")
    for folder in ("backup", "one", "two"):
        (tmp_path / folder).mkdir()
    (tmp_path / "names.txt").write_text("hello\n")
    for folder in (".", "venv", "my env"):
        scripts = tmp_path / folder / "Scripts"
        scripts.mkdir(parents=True)
        (scripts / "Activate.ps1").write_text("'activated'\n")

    assert run(command, tmp_path).returncode != 0

    (suggestion,) = suggestions(rule_id, command)
    # Remove-Item Env:KEY fails when KEY is not set in this fresh process.
    setup = "$env:KEY = 'abc'\n" if rule_id == "unset" else ""
    result = run(f"{setup}{suggestion}\n{proof}", tmp_path)
    assert result.returncode == 0, result.stderr
    output = "\n".join(line.strip() for line in result.stdout.splitlines() if line.strip())
    assert output.endswith(expected)


def test_command_v_finds_executable(tmp_path):
    command = "command -v cmd.exe"
    # PowerShell may try Get-Command for "command" and return no matches
    # without an error. Check whether it actually found the executable.
    original = run(f"({command}).Name", tmp_path)
    assert original.returncode != 0 or original.stdout.strip().lower() != "cmd.exe"

    (suggestion,) = suggestions("command-v", command)
    # Check the resolved name directly instead of relying on table formatting.
    result = run(f"({suggestion}).Name", tmp_path)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().lower() == "cmd.exe"


def test_echo_suggestions_write_utf8_with_a_single_bom(tmp_path):
    (write,) = suggestions("echo-to-file", 'echo "café" > menu.txt')
    (append,) = suggestions("echo-to-file", "echo '茶' >> menu.txt")
    result = run(f"{write}\n{append}", tmp_path)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "menu.txt").read_bytes() == codecs.BOM_UTF8 + "café\r\n茶\r\n".encode("utf-8")


@pytest.mark.parametrize(
    "text",
    [
        '{"name":"Ada"}',
        '{"name":"Ada Lovelace"}',
        '{"name": "Ada Lovelace"}',
        '["a b"]',
        r'{"a":"say \"hi\""}',
        r'{"a":"say \"hi you\""}',
    ],
)
def test_json_suggestions_arrive_in_one_piece(tmp_path, text):
    (tmp_path / "show.py").write_text("import sys\nprint(*sys.argv[1:], sep='\\n')\n")

    def arrives(command):
        result = run(command.replace("python", f"& '{sys.executable}'", 1), tmp_path)
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()

    in_double_quotes = text.replace("\\", "\\\\").replace('"', '\\"')
    for command in (f"python show.py '{text}'", f'python show.py "{in_double_quotes}"'):
        result = run(command.replace("python", f"& '{sys.executable}'", 1), tmp_path)
        assert result.returncode != 0 or result.stdout.strip() != text
        (suggestion,) = suggestions("json-quotes", command)
        assert json.loads(arrives(suggestion)) == json.loads(text)


def test_the_note_about_a_variable_in_json_works(tmp_path):
    (tmp_path / "show.py").write_text("import sys\nprint(*sys.argv[1:], sep='\\n')\n")
    command = r"""$env:NAME = 'Ada'; & 'PYTHON' show.py "{\`"name\`":\`"$env:NAME\`"}" """
    result = run(command.replace("PYTHON", sys.executable), tmp_path)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"name": "Ada"}


@pytest.mark.parametrize("command", ["chmod +x run.sh", "echo one \\\n  --two", "echo hello &", "./install.sh"])
def test_original_fails(tmp_path, command):
    assert run(command, tmp_path).returncode != 0


@pytest.mark.parametrize(
    "command",
    ["mkdir -p one/two", "mkdir folder; rm -r folder", "cp a.txt b.txt", "cp -r one two"],
)
def test_commands_we_leave_alone_do_work(tmp_path, command):
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "one").mkdir()
    assert run(command, tmp_path).returncode == 0
