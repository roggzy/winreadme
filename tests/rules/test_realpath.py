import pytest
from helpers import notes, suggestions

NOTE = (
    "PowerShell has no direct match for these options; "
    "(Resolve-Path file).Path covers the plain case"
)


@pytest.mark.parametrize(
    "command, expected",
    [
        ("realpath notes.txt", "(Resolve-Path notes.txt).Path"),
        ("readlink -f notes.txt", "(Resolve-Path notes.txt).Path"),
        ("readlink --canonicalize notes.txt", "(Resolve-Path notes.txt).Path"),
        ("realpath a.txt b.txt", "(Resolve-Path a.txt, b.txt).Path"),
    ],
)
def test_flags(command, expected):
    assert suggestions("realpath", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "realpath -m notes.txt",
        "realpath --relative-to=src notes.txt",
        "readlink notes.txt",
        "readlink -n notes.txt",
    ],
)
def test_other_options_get_only_a_note(command):
    assert suggestions("realpath", command) == [""]
    assert notes("realpath", command) == [NOTE]


@pytest.mark.parametrize(
    "command", ["npm run realpath", "realpath", "./realpath notes.txt"]
)
def test_leaves_alone(command):
    assert suggestions("realpath", command) == []


def test_wildcard_gets_only_a_note():
    assert suggestions("realpath", "realpath *.txt") == [""]
    assert notes("realpath", "realpath *.txt") == [
        "Resolve-Path treats * ? [ as wildcards and can match "
        "several files, so there is no direct match for a pattern"
    ]
