import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("git stash pop stash@{0}", 'git stash pop "stash@{0}"'),
        ("git checkout HEAD@{1}", 'git checkout "HEAD@{1}"'),
        ("git rev-parse @{upstream}", 'git rev-parse "@{upstream}"'),
    ],
)
def test_flags(command, expected):
    assert suggestions("git-brace", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        'git stash pop "stash@{0}"',
        "git stash pop 'stash@{0}'",
        'git checkout "HEAD@{1}"',
        "git checkout 'HEAD@{1}'",
        'git rev-parse "@{upstream}"',
        "git rev-parse '@{upstream}'",
        "git stash pop",
    ],
)
def test_leaves_alone(command):
    assert suggestions("git-brace", command) == []
