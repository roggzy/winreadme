import pytest
from helpers import notes, suggestions

NOTE = "Use Git Bash or WSL"


@pytest.mark.parametrize(
    "command",
    ["./install.sh", "bash install.sh", "sh install.sh", "bash ./scripts/install.sh", 'sh "install.sh"'],
)
def test_flags(command):
    assert suggestions("shell-script", command) == [""]
    assert notes("shell-script", command) == [NOTE]


@pytest.mark.parametrize(
    "command",
    ["./app", "./gradlew", "bash", "sh -c 'echo hi'", "echo install.sh", "python install.py"],
)
def test_leaves_alone(command):
    assert suggestions("shell-script", command) == []
