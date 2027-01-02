import pytest
from helpers import notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("PORT=3000 npm start", '$env:PORT = "3000"\nnpm start'),
        ("CI=1 rm -rf dist", '$env:CI = "1"\nRemove-Item -Recurse -Force dist'),
        ("A=1 B=2 touch a.txt", '$env:A = "1"\n$env:B = "2"\nNew-Item -ItemType File a.txt'),
        ("GOPATH=~/go go build", '$env:GOPATH = "$HOME/go"\ngo build'),
        ("A=1 B='x y' node app.js", "$env:A = \"1\"\n$env:B = 'x y'\nnode app.js"),
        ("cd app && DEBUG=1 npm test", '$env:DEBUG = "1"\nnpm test'),
    ],
)
def test_flags(command, expected):
    assert suggestions("inline-variable", command) == [expected]


def test_keeps_advice_without_suggesting_an_assignment_on_its_own():
    command = "CI=1 chmod +x run.sh"
    assert suggestions("inline-variable", command) == [""]
    assert "Skip this step" in notes("inline-variable", command)[0]


def test_fixes_the_command_inside_a_longer_suggestion():
    assert suggestions("and-operator", "npm ci && CI=1 rm -rf dist") == [
        'npm ci\n$env:CI = "1"\nRemove-Item -Recurse -Force dist'
    ]


@pytest.mark.parametrize(
    "command", ["PORT=3000", "docker run -e PORT=3000 app", "npm install --prefix=lib"]
)
def test_leaves_alone(command):
    assert suggestions("inline-variable", command) == []
