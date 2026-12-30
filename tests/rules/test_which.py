import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("which python", "(Get-Command python).Source"),
        ("which git", "(Get-Command git).Source"),
    ],
)
def test_flags(command, expected):
    assert suggestions("which", command) == [expected]


@pytest.mark.parametrize(
    "command",
    ["npm run which", "which", "which -a python", "echo which python"],
)
def test_leaves_alone(command):
    assert suggestions("which", command) == []
