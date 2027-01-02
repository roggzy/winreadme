import pytest
from helpers import notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("basename docs/guide.md", "Split-Path -Leaf docs/guide.md"),
        ("dirname docs/guide.md", "Split-Path docs/guide.md"),
    ],
)
def test_flags(command, expected):
    assert suggestions("basename-dirname", command) == [expected]


def test_basename_with_suffix_gets_only_a_note():
    assert suggestions("basename-dirname", "basename a.md .md") == [""]  # note only, no command
    assert notes("basename-dirname", "basename a.md .md") == [
        'Split-Path -Leaf a.md keeps the ".md" ending; remove it as a separate step'
    ]


@pytest.mark.parametrize(
    "command",
    [
        "npm run basename",
        "npm run dirname",
        "basename -a a.md b.md",
        "dirname a/b c/d",
        "basename",
    ],
)
def test_leaves_alone(command):
    assert suggestions("basename-dirname", command) == []
    assert notes("basename-dirname", command) == []


def test_dirname_bare_filename_gets_only_a_note():
    assert suggestions("basename-dirname", "dirname guide.md") == [""]
    assert notes("basename-dirname", "dirname guide.md") == [
        'dirname guide.md prints "." in the shell, but '
        "Split-Path guide.md prints nothing, so there is no direct match"
    ]
