import pytest
from helpers import suggestions


@pytest.mark.parametrize("name", ["node", "python3.11", "git-lfs", "cmd.exe"])
def test_command_lookup(name):
    assert suggestions("command-v", f"command -v {name}") == [f"Get-Command {name}"]


@pytest.mark.parametrize(
    "command",
    [
        "npm run command",
        "echo command -v node",
        "command -V node",
        "command -v",
        "command -v node npm",
        "command -v $tool",
        "command -v node*",
        "command -v --help",
        "command -v node >/dev/null",
    ],
)
def test_leaves_alone(command):
    assert suggestions("command-v", command) == []
