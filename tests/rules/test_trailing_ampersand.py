import pytest
from helpers import notes, suggestions


@pytest.mark.parametrize(
    "command",
    [
        "npm start &",
        "npm start&",
        "npm run api & npm run web",
        "npm run a & npm run b &",
        "make |& tee build.log &",
    ],
)
def test_flags(command):
    assert suggestions("trailing-ampersand", command) == [""]
    assert notes("trailing-ampersand", command) == ["Open a second window"]


@pytest.mark.parametrize(
    "command",
    [
        "npm install && npm start",
        "npm test 2>&1",
        "npm test &> out.log",
        "npm test &>> out.log",
        "make |& tee build.log",
        'echo "npm start &"',
        'echo "a & b"',
        "echo 'npm start &'",
        "echo 'a & b'",
        "npm start",
    ],
)
def test_leaves_alone(command):
    assert suggestions("trailing-ampersand", command) == []
    assert notes("trailing-ampersand", command) == []
