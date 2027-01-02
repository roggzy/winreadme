import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("cp a.txt b.txt backup", "Copy-Item a.txt, b.txt backup"),
        ("cp -r one two backup", "Copy-Item -Recurse one, two backup"),
        ("cp -R one two three backup", "Copy-Item -Recurse one, two, three backup"),
    ],
)
def test_flags(command, expected):
    assert suggestions("cp-several", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "cp a.txt b.txt",
        "cp -r one two",
        "cp a.txt backup",
        "cp -f a.txt b.txt backup",
    ],
)
def test_leaves_alone(command):
    assert suggestions("cp-several", command) == []
