"""Which blocks get checked, and which are left alone."""

import pytest
from helpers import findings
from winreadme.checker import check_text

EXPORT = "```bash\nexport KEY=abc\n```\n"


def count(text):
    return len(check_text(text))


@pytest.mark.parametrize("language", ["bash", "sh", "shell", "zsh", "console", ""])
def test_checks_shell_blocks(language):
    assert len(findings("export KEY=abc", language)) == 1


@pytest.mark.parametrize("language", ["python", "dockerfile", "yaml", "powershell"])
def test_skips_other_languages(language):
    assert findings("export KEY=abc", language) == []
    assert findings("$ hatch env create && hatch run test", language) == []


@pytest.mark.parametrize("language", ["fish", "ksh"])
def test_checks_blocks_for_less_common_shells(language):
    assert [f.rule_id for f in findings("touch a.txt", language)] == ["touch"]


@pytest.mark.parametrize("language", ["shell-script", "shellscript"])
def test_checks_shell_script_blocks(language):
    assert len(findings("export KEY=abc", language)) == 1


@pytest.mark.parametrize("language", ["shell-script", "shellscript"])
def test_skips_shebang_files(language):
    assert findings("#!/bin/bash\nexport KEY=abc", language) == []


def test_setting_a_variable_in_fish_is_not_reported():
    assert findings("set -x KEY abc\nset -gx PATH ~/bin $PATH", "fish") == []


@pytest.mark.parametrize(
    "command",
    [
        "bun install && bun dev",
        "dotnet build && dotnet test",
        "echo one && echo two",
        "hatch env create && hatch run test",
        "kubectl apply -f app.yaml && kubectl get pods",
        "terraform init && terraform plan",
        "$ hatch env create && hatch run test",
    ],
)
def test_checks_unlabelled_shell_commands(command):
    assert [f.rule_id for f in findings(command, "")] == ["and-operator"]


def test_dollar_prompt_marks_an_unknown_command_and_skips_output():
    text = "Ready\n  $ mytool build && mytool test\noutput && more output"
    (result,) = findings(text, "")
    assert result.rule_id == "and-operator"
    assert result.found == "mytool build && mytool test"


def test_skips_unlabelled_block_that_is_not_shell():
    assert count("```\nif (a && b) { run(); }\n```\n") == 0
    assert count("```\nname = 1 && 2\n```\n") == 0
    assert findings("12:34:56 INFO started\ntotal 4\nstatus && details", "") == []
    assert findings("Prices in $ per item && per box", "") == []
    assert findings("$ready && $enabled", "") == []


def test_skips_ordinary_sentences():
    assert count("Then run export KEY=abc and `export KEY=abc`.\n") == 0


@pytest.mark.parametrize(
    "label",
    [
        "## Mac",
        "On a Mac:",
        "## macOS",
        "## Linux / Mac",
        "On macOS and Linux:",
        "Set the MAC address on Linux:",
        "**Ubuntu**",
        "## Windows (WSL)",
    ],
)
def test_skips_unix_sections(label):
    assert count(f"{label}\n\n{EXPORT}") == 0


@pytest.mark.parametrize(
    "label", ["## Set the MAC address", "Check MAC addresses:", "## MAC-address"]
)
def test_mac_address_is_not_a_mac_only_label(label):
    text = f"{label}\n\n```bash\ntouch a.txt\n```\n"
    assert [f.rule_id for f in check_text(text)] == ["touch"]


@pytest.mark.parametrize(
    "label",
    [
        "If you're not on Windows, run:",
        "## Non-Windows",
        "On every system except Windows:",
        "This doesn't work on Windows:",
        "This doesn’t work on Windows:",
        "This does not work on Windows:",
    ],
)
def test_windows_exclusion_skips_only_its_own_block(label):
    text = f"{EXPORT}\n{label}\n\n```bash\ntouch a.txt\n```\n"
    assert [f.rule_id for f in check_text(text)] == ["export"]


def test_windows_exclusion_is_not_an_inline_alternative():
    assert count(f"{EXPORT}\n`export` doesn't work on Windows.\n") == 1


def test_windows_alternative_after_an_exclusion_still_counts():
    note = "This doesn't work on Windows. Use PowerShell: `$env:KEY = 'abc'`."
    assert count(f"{EXPORT}\n{note}\n") == 0


@pytest.mark.parametrize("label", ["## Install", "On Linux, macOS and Windows:", "## Windows"])
def test_checks_sections_that_include_windows(label):
    assert count(f"{label}\n\n{EXPORT}") == 1


def test_unix_heading_ends_at_the_next_heading():
    assert count(f"## Linux\n\n{EXPORT}\n## Usage\n\n{EXPORT}") == 1


@pytest.mark.parametrize(
    "windows",
    [
        '```powershell\n$env:KEY = "abc"\n```\n',
        "On Windows:\n\n```\nset KEY=abc\n```\n",
        "### Windows\n\n```\nset KEY=abc\n```\n",
        "On Windows, use `set KEY=abc`.\n",
    ],
)
def test_quiet_when_a_windows_version_is_nearby(windows):
    assert count(f"## Install\n\n{EXPORT}\n{windows}") == 0


def test_windows_version_in_another_section_does_not_count():
    other = "## Other\n\n```powershell\ndir\n```\n"
    assert count(f"## Install\n\n{EXPORT}\n{other}") == 1


def test_windows_note_for_another_command_does_not_hide_and_operator():
    text = """## Setup

```bash
nvm install && nvm use
```

```bash
cp .env.example .env
# Windows: copy .env.example .env
```

On Windows:

```powershell
git config core.symlinks true
```
"""
    found = check_text(text)
    assert [finding.rule_id for finding in found] == ["and-operator"]
    assert found[0].found == "nvm install && nvm use"


def test_comments_inside_a_block():
    assert findings("export KEY=abc  # on Windows: set KEY=abc") == []
    assert findings("export KEY=abc  # Linux only") == []
    assert len(findings("touch a.txt  # set the MAC address")) == 1
    assert findings("# macOS\nexport KEY=abc") == []
    assert len(findings("# macOS\nls\n\nexport KEY=abc")) == 1


def test_skips_linux_package_managers():
    assert findings("sudo apt update && sudo apt install git") == []
    assert findings("brew install git && brew upgrade") == []


@pytest.mark.parametrize(
    "command",
    [
        "sudo -E apt-get install git",
        "sudo -u root apt-get update",
        "sudo --user root -- apt-get update",
        "DEBIAN_FRONTEND=noninteractive apt-get install -y git",
        "sudo DEBIAN_FRONTEND=noninteractive apt-get install -y git",
        "npm ci && sudo -E apt-get install git",
    ],
)
def test_skips_linux_package_managers_after_options_and_variables(command):
    assert findings(command) == []


@pytest.mark.parametrize(
    "command, rule_id",
    [
        ("PORT=3000 npm start", "inline-variable"),
        ("sudo npm install -g app", "sudo"),
        ("sudo -E npm install -g app", "sudo"),
        ("sudo -u snap npm start", "sudo"),
        ("PORT=3000 npm run apt-get", "inline-variable"),
    ],
)
def test_checks_other_commands_after_options_and_variables(command, rule_id):
    assert [finding.rule_id for finding in findings(command)] == [rule_id]


def test_ignore_comment():
    assert count(f"<!-- winreadme: ignore -->\n{EXPORT}") == 0
    assert count(f"<!-- winreadme: ignore export -->\n{EXPORT}") == 0
    assert count(f"<!-- winreadme: ignore touch, sudo -->\n{EXPORT}") == 1
    assert count(f"{{/* winreadme: ignore */}}\n{EXPORT}") == 0
    assert count(f"{{/* winreadme: ignore export */}}\n{EXPORT}") == 0
    assert count(f"{{/* winreadme: ignore touch, sudo */}}\n{EXPORT}") == 1


def test_ignore_comment_covers_one_block():
    assert count(f"<!-- winreadme: ignore -->\n{EXPORT}\n{EXPORT}") == 1


def suggestion(command, rule_id):
    (result,) = [f.suggestion for f in findings(command) if f.rule_id == rule_id]
    return result


def test_suggestions_include_fixes_from_other_rules():
    assert (
        suggestion("python -m venv venv && source venv/bin/activate", "and-operator")
        == "python -m venv venv\nvenv\\Scripts\\Activate.ps1"
    )
    assert suggestion("chmod +x run.sh && npm start", "and-operator") == "npm start"
    assert (
        suggestion("PORT=1 npm start \\\n  --open", "line-continuation")
        == '$env:PORT = "1"\nnpm start --open'
    )


@pytest.mark.parametrize(
    "command, rule_id, expected",
    [
        (
            "touch a && touch a b",
            "and-operator",
            "New-Item -ItemType File a\nNew-Item -ItemType File a, b",
        ),
        (
            "touch a b && touch a",
            "and-operator",
            "New-Item -ItemType File a, b\nNew-Item -ItemType File a",
        ),
        (
            'touch a && echo "touch a" && touch a',
            "and-operator",
            'New-Item -ItemType File a\necho "touch a"\nNew-Item -ItemType File a',
        ),
        (
            "chmod +x run && chmod +x run.sh && npm start",
            "and-operator",
            "npm start",
        ),
        (
            "touch a; \\\n  touch a b",
            "line-continuation",
            "New-Item -ItemType File a; New-Item -ItemType File a, b",
        ),
    ],
)
def test_a_fix_only_goes_into_its_own_command(command, rule_id, expected):
    assert suggestion(command, rule_id) == expected


def test_a_step_without_a_replacement_is_kept_and_explained():
    (result,) = [
        f for f in findings("npm install && sudo -u app npm start") if f.rule_id == "and-operator"
    ]
    assert result.suggestion == "npm install\nsudo -u app npm start"
    assert result.note.splitlines()[-1] == 'Change "sudo -u app npm start" too, see sudo'

    (result,) = [
        f for f in findings("chmod +x run.sh && npm start") if f.rule_id == "and-operator"
    ]
    assert result.suggestion == "npm start"
    assert "too, see" not in result.note


def test_one_report_when_a_continued_command_is_split():
    assert [f.rule_id for f in findings("npm ci && \\\n  npm start")] == ["and-operator"]


def test_reports_the_line_in_the_document():
    assert [f.line for f in check_text("# Title\n\n```bash\nls\nexport KEY=abc\n```\n")] == [5]
