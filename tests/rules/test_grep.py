import pytest
from helpers import notes, suggestions

CASE_NOTE = "Select-String ignores case unless you add -CaseSensitive"


@pytest.mark.parametrize(
    "command, expected",
    [
        ("grep error app.log", "Select-String error app.log"),
        ("npm test | grep error", "Select-String error"),
        ("grep error a.log b.log", "Select-String error a.log, b.log"),
        ('grep "two words" app.log', 'Select-String "two words" app.log'),
    ],
)
def test_flags(command, expected):
    assert suggestions("grep", command) == [expected]
    assert notes("grep", command) == [CASE_NOTE]


@pytest.mark.parametrize("command", ["grep -r error .", "grep -i error app.log"])
def test_options_get_a_note(command):
    assert suggestions("grep", command) == [""]
    assert notes("grep", command) == [CASE_NOTE]


@pytest.mark.parametrize(
    "command",
    ["git grep error", "npm run grep", "grep", "Select-String error app.log"],
)
def test_leaves_alone(command):
    assert suggestions("grep", command) == []
    assert notes("grep", command) == []
