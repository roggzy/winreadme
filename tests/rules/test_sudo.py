import pytest
from helpers import notes, suggestions


def test_flags():
    command = "sudo npm install -g app"
    assert suggestions("sudo", command) == ["npm install -g app"]
    assert notes("sudo", command) == ['Open PowerShell with "Run as administrator" first']


def test_flags_with_options():
    assert suggestions("sudo", "sudo -u web npm start") == [""]


@pytest.mark.parametrize("command", ["npm install", "echo sudo", "sudo apt install git"])
def test_leaves_alone(command):
    assert suggestions("sudo", command) == []


@pytest.mark.parametrize(
    "command, expected",
    [
        ("sudo rm -rf dist", "Remove-Item -Recurse -Force dist"),
        ("sudo touch a.txt", "New-Item -ItemType File a.txt"),
        ("sudo npm test 2>/dev/null", "npm test 2>$null"),
        ("sudo npm install -g app", "npm install -g app"),
    ],
)
def test_fixes_the_command_behind_sudo(command, expected):
    assert suggestions("sudo", command) == [expected]
    assert notes("sudo", command) == ['Open PowerShell with "Run as administrator" first']


def test_fixes_it_inside_a_longer_command():
    assert suggestions("and-operator", "npm ci && sudo rm -rf dist") == [
        "npm ci\nRemove-Item -Recurse -Force dist"
    ]


def test_keeps_the_advice_for_the_command_behind_sudo():
    assert suggestions("sudo", "sudo chmod +x run.sh") == [""]
    assert "Skip this step" in notes("sudo", "sudo chmod +x run.sh")[0]


def test_no_suggestion_when_the_whole_command_only_gets_advice():
    assert suggestions("sudo", "sudo mysql app < schema.sql &") == [""]
