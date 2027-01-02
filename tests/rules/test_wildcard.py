import pytest
from helpers import notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("python check.py *.txt", "python check.py (Get-ChildItem *.txt -Name)"),
        ("node build.js src/*.js --watch", "node build.js (Get-ChildItem src/*.js).FullName --watch"),
        ("python -m black *.py", "python -m black (Get-ChildItem *.py -Name)"),
    ],
)
def test_flags(command, expected):
    assert suggestions("wildcard", command) == [expected]


def test_gives_advice_for_folders_inside_folders():
    assert suggestions("wildcard", "node lint.js src/**/*.js") == [""]
    assert "-Recurse" in notes("wildcard", "node lint.js src/**/*.js")[0]


@pytest.mark.parametrize(
    "command",
    [
        "git add *.txt",
        "rm *.txt",
        "python check.py '*.txt'",
        'node test.js "src/*.js"',
        "node test.js --match=*.js",
        "python -c 'print(2 * 3)'",
        "python check.py a.txt",
    ],
)
def test_leaves_alone(command):
    assert suggestions("wildcard", command) == []
