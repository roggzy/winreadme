import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("ls -la", "Get-ChildItem -Force"),
        ("ls -la docs", "Get-ChildItem -Force docs"),
    ],
)
def test_flags(command, expected):
    assert suggestions("ls-la", command) == [expected]


@pytest.mark.parametrize("command", ["ls", "ls folder", "ls -l", "ls -a", "ls -lh", "npm run ls"])
def test_leaves_alone(command):
    assert suggestions("ls-la", command) == []
