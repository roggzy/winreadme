import pytest
from helpers import findings, notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("if [ -f .env ]; then echo yes; fi", "if (Test-Path .env) { echo yes }"),
        ("if [[ -d dist ]]; then rm -r dist; fi", "if (Test-Path dist) { rm -r dist }"),
        ("if [ ! -e a.txt ]; then echo no; fi", "if (-not (Test-Path a.txt)) { echo no }"),
    ],
)
def test_flags(command, expected):
    assert suggestions("if-block", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        'if [ "$A" = "b" ]; then echo yes; fi',
        "if [ -f a.txt ]; then echo a; else echo b; fi",
        "if [ ! -f .env ]; then touch .env; fi",
        "if [ -d dist ]; then rm -rf dist; fi",
        "if [ -f a.txt ]; then\n  echo a\nfi",
    ],
)
def test_gives_advice_for_anything_longer(command):
    assert suggestions("if-block", command) == [""]
    assert notes("if-block", command) == ["PowerShell writes it as: if (condition) { commands }"]


def test_reports_several_lines_once_on_the_first():
    reports = findings("echo start\nif [ -f a.txt ]\nthen\n  echo a\nfi")
    assert [(f.rule_id, f.line) for f in reports] == [("if-block", 3)]


@pytest.mark.parametrize("command", ["echo 'if [ -f a ]; then b; fi'", "npm run if", "gif [ a ]"])
def test_leaves_alone(command):
    assert suggestions("if-block", command) == []
