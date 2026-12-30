"""Check our claims against the real Windows PowerShell 5.1.

Each case is a harmless command. The original must fail and our suggestion must
work. These tests are skipped on macOS and Linux.
"""

import os
import shutil
import subprocess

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
        ("export", 'export PATH="$PATH:/extra"', "$env:PATH.EndsWith(';/extra')", "True"),
        ("export", 'export URL="$KEY:80"', "$env:URL", ":80"),
        ("inline-variable", "KEY=abc cmd /c echo hello", "$env:KEY", "hello\nabc"),
        ("and-operator", "echo one && echo two", "", "one\ntwo"),
        ("rm-force", "rm -rf old1 old2", "Test-Path old1, old2", "False\nFalse"),
        ("rm-force", "rm -f old.txt", "Test-Path old.txt", "False"),
        ("mkdir-several", "mkdir -p new1 new2/sub", "Test-Path new1, new2/sub", "True\nTrue"),
        ("touch", "touch a.txt b.txt", "Test-Path a.txt, b.txt -PathType Leaf", "True\nTrue"),
        ("head-tail", "head -n 2 app.log", "", "two"),
        ("head-tail", "tail -n 1 app.log", "", "three"),
        ("activate-venv", "source venv/bin/activate", "", "activated"),
    ],
)
def test_suggestion_works_where_the_original_fails(tmp_path, rule_id, command, proof, expected):
    (tmp_path / "old1").mkdir()
    (tmp_path / "old2").mkdir()
    (tmp_path / "old.txt").touch()
    (tmp_path / "app.log").write_text("one\ntwo\nthree\n")
    scripts = tmp_path / "venv" / "Scripts"
    scripts.mkdir(parents=True)
    (scripts / "Activate.ps1").write_text("'activated'\n")

    assert run(command, tmp_path).returncode != 0

    (suggestion,) = suggestions(rule_id, command)
    result = run(f"{suggestion}\n{proof}", tmp_path)
    assert result.returncode == 0, result.stderr
    output = "\n".join(line.strip() for line in result.stdout.splitlines() if line.strip())
    assert output.endswith(expected)


@pytest.mark.parametrize("command", ["chmod +x run.sh", "echo one \\\n  --two"])
def test_original_fails(tmp_path, command):
    assert run(command, tmp_path).returncode != 0


@pytest.mark.parametrize("command", ["mkdir -p one/two", "mkdir folder; rm -r folder"])
def test_commands_we_leave_alone_do_work(tmp_path, command):
    assert run(command, tmp_path).returncode == 0
