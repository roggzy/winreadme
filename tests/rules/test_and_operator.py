import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("npm install && npm start", "npm install\nnpm start"),
        ("cd app && npm ci && npm test", "cd app\nnpm ci\nnpm test"),
        ("cd app; npm install && npm start", "cd app\nnpm install\nnpm start"),
        ("cd app && npm install; npm start", "cd app\nnpm install\nnpm start"),
        ("cd app; cat a | sort && ls", ""),
        ("cat a | sort && ls", ""),
    ],
)
def test_flags(command, expected):
    assert suggestions("and-operator", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "npm install",
        "npm install; npm start",
        'docker run app sh -c "npm ci && npm test"',
        "echo 'a && b'",
        "a && b || c",
    ],
)
def test_leaves_alone(command):
    assert suggestions("and-operator", command) == []
