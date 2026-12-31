import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("PORT=3000 npm start", '$env:PORT = "3000"\nnpm start'),
        ("GOPATH=~/go go build", '$env:GOPATH = "$HOME/go"\ngo build'),
        ("A=1 B='x y' node app.js", "$env:A = \"1\"\n$env:B = 'x y'\nnode app.js"),
        ("cd app && DEBUG=1 npm test", '$env:DEBUG = "1"\nnpm test'),
    ],
)
def test_flags(command, expected):
    assert suggestions("inline-variable", command) == [expected]


@pytest.mark.parametrize(
    "command", ["PORT=3000", "docker run -e PORT=3000 app", "npm install --prefix=lib"]
)
def test_leaves_alone(command):
    assert suggestions("inline-variable", command) == []
