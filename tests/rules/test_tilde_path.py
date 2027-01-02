import pytest
from helpers import findings, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("python ~/tools/setup.py", "python $HOME/tools/setup.py"),
        ("ssh -i ~/.ssh/key me@host", "ssh -i $HOME/.ssh/key me@host"),
        ("git clone https://x.com/a ~/a", "git clone https://x.com/a $HOME/a"),
    ],
)
def test_flags(command, expected):
    assert suggestions("tilde-path", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "cd ~/app",
        "cat ~/a.txt",
        "ls ~/app",
        "Get-Content ~/a.txt",
        'python "~/a.py"',
        "python a~/b.py",
        "scp a.txt me@host:~/a.txt",
        "npm test > ~/log.txt",
        "npm install lodash@~4",
    ],
)
def test_leaves_alone(command):
    assert suggestions("tilde-path", command) == []


def test_leaves_commands_with_their_own_rule():
    assert [f.rule_id for f in findings("touch ~/a.txt")] == ["touch"]
