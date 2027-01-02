import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("unset API_KEY", "Remove-Item Env:API_KEY"),
        ("unset ONE TWO", "Remove-Item Env:ONE\nRemove-Item Env:TWO"),
    ],
)
def test_flags(command, expected):
    assert suggestions("unset", command) == [expected]


@pytest.mark.parametrize(
    "command",
    ["git config --unset name", "npm run unset", "unset", "unset -f greet"],
)
def test_leaves_alone(command):
    assert suggestions("unset", command) == []
