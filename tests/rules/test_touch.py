import pytest
from helpers import notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("touch .env", "New-Item -ItemType File .env"),
        ("touch a.txt b.txt", "New-Item -ItemType File a.txt, b.txt"),
    ],
)
def test_flags(command, expected):
    assert suggestions("touch", command) == [expected]


def test_existing_file_note():
    assert notes("touch", "touch .env") == ["Skip this step if the file already exists"]


@pytest.mark.parametrize("command", ["npm run touch", "touch -d yesterday a.txt"])
def test_leaves_alone(command):
    assert suggestions("touch", command) == []
