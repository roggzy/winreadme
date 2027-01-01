import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("git diff > fix.patch", "git diff --output=fix.patch"),
        ("git diff>fix.patch", "git diff --output=fix.patch"),
        ("git diff --staged > fix.patch", "git diff --output=fix.patch --staged"),
        ("git diff HEAD~1 HEAD > changes.diff", "git diff --output=changes.diff HEAD~1 HEAD"),
        ("git diff --staged -- src/app.py > fix.patch", "git diff --output=fix.patch --staged -- src/app.py"),
    ],
)
def test_flags(command, expected):
    assert suggestions("git-diff-redirect", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "git diff",
        "git diff --staged",
        "git log > log.txt",
        "git diff --output=fix.patch",
        "git diff > /dev/null",
        "git diff 2>errors.log",
        "git diff >> fix.patch",
        "git diff >&2",
        'git diff -S ">"',
    ],
)
def test_leaves_alone(command):
    assert suggestions("git-diff-redirect", command) == []
