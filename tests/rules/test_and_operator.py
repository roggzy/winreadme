import pytest
from helpers import notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("npm install && npm start", "npm install\nnpm start"),
        ("cd app && npm ci && npm test", "cd app\nnpm ci\nnpm test"),
        ("cat a | sort && ls", ""),
        ('echo one && echo "two &"', 'echo one\necho "two &"'),
        (r"echo one && echo two\&", "echo one\necho two\\&"),
        ("echo one && npm test 2>&1", "echo one\nnpm test 2>&1"),
    ],
)
def test_flags(command, expected):
    assert suggestions("and-operator", command) == [expected]


@pytest.mark.parametrize(
    "command",
    ["npm install", 'docker run app sh -c "npm ci && npm test"', "echo 'a && b'", "a && b || c"],
)
def test_leaves_alone(command):
    assert suggestions("and-operator", command) == []


@pytest.mark.parametrize(
    "command, expected",
    [
        ("npm install && npm start &", "npm install\nnpm start"),
        ("echo setup && touch ready&", "echo setup\nNew-Item -ItemType File ready"),
    ],
)
def test_background_chain(command, expected):
    assert suggestions("and-operator", command) == [expected]
    assert notes("trailing-ampersand", command) == ["Open a second window"]


def test_does_not_split_a_background_command_in_the_middle():
    assert suggestions("and-operator", "npm ci && npm run api & npm run web") == [""]
