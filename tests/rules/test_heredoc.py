import pytest
from helpers import notes, suggestions

WRITE = "cat > .env <<EOF\nPORT=3000\nEOF"
HERE = "@'\nPORT=3000\n'@ | Set-Content .env"


def test_flags_a_file_write():
    assert suggestions("heredoc", WRITE) == [HERE]
    assert notes("heredoc", WRITE) == ["Put the closing '@ at the start of its line"]


@pytest.mark.parametrize(
    "command, expected",
    [
        ("cat >> .env <<EOF\nPORT=3000\nEOF", "@'\nPORT=3000\n'@ | Add-Content .env"),
        ("cat <<EOF > .env\nPORT=3000\nEOF", HERE),
        ("cat > .env <<'EOF'\nPORT=$HOME\nEOF", "@'\nPORT=$HOME\n'@ | Set-Content .env"),
    ],
)
def test_flags_other_file_writes(command, expected):
    assert suggestions("heredoc", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        'grep foo <<< "bar"',
        'echo "use <<EOF"',
        "cat <<EOF\nPORT=3000\nEOF",
        "cat > .env <<EOF\nPORT=$HOME\nEOF",
        "cat > .env <<EOF\n'@\nEOF",
        "ls",
    ],
)
def test_leaves_alone(command):
    assert suggestions("heredoc", command) == []
