import pytest
from helpers import findings, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("echo `whoami`", "echo $(whoami)"),
        ('echo "I am `whoami` here"', 'echo "I am $(whoami) here"'),
        ("ls `pwd`/docs", 'ls "$(pwd)/docs"'),
        ("docker rm `docker ps -aq`", "docker rm $(docker ps -aq)"),
    ],
)
def test_flags(command, expected):
    assert suggestions("backticks", command) == [expected]


@pytest.mark.parametrize(
    "command", ["echo 'use `whoami`'", r"echo \`whoami\`", "echo $(whoami)", 'git commit -m "fix"', "- Run `npm test`"]
)
def test_leaves_alone(command):
    assert suggestions("backticks", command) == []


def test_reports_an_assignment_only_once():
    assert [f.rule_id for f in findings("export ME=`whoami`")] == ["export"]
