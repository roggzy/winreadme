import pytest
from helpers import findings, suggestions

from winreadme.checker import check_text


@pytest.mark.parametrize(
    "command, expected",
    [
        ("VERSION=1.2.3", '$env:VERSION = "1.2.3"'),
        ("ROOT=~", '$env:ROOT = "$HOME"'),
        ('NAME="Ada L"', '$env:NAME = "Ada L"'),
        ("A=1 B=2", '$env:A = "1"\n$env:B = "2"'),
    ],
)
def test_flags(command, expected):
    assert suggestions("set-variable", command) == [expected]


def test_flags_it_between_other_commands():
    reports = findings("VERSION=1.2.3\nnpm version patch")
    assert [(f.rule_id, f.line) for f in reports] == [("set-variable", 2)]


@pytest.mark.parametrize("command", ["NAMES=(a b)", "STATUS=$?", "npm config set a=b", "make CC=gcc", "echo A=1"])
def test_leaves_alone(command):
    assert suggestions("set-variable", command) == []


def test_reports_a_variable_in_front_of_a_command_once():
    assert [f.rule_id for f in findings("NAME=abc npm start")] == ["inline-variable"]


def test_leaves_a_list_of_settings_alone():
    assert findings("# Settings\nPORT=3000\nNAME=abc") == []
    assert check_text("Add this to `.env`:\n\n```sh\nPORT=3000\n```\n") == []
