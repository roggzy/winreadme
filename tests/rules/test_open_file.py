import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("open http://localhost:3000", "Start-Process http://localhost:3000"),
        ("xdg-open report.html", "Start-Process report.html"),
    ],
)
def test_flags(command, expected):
    assert suggestions("open", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "npm run open",
        "code open.txt",
        "open -a Safari http://localhost:3000",
        "open",
        "xdg-open",
    ],
)
def test_leaves_alone(command):
    assert suggestions("open", command) == []
