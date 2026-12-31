import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("export API_KEY=abc", '$env:API_KEY = "abc"'),
        ('export API_KEY="a b"', '$env:API_KEY = "a b"'),
        ("export API_KEY='a b'", "$env:API_KEY = 'a b'"),
        ("export A=1 B=2", '$env:A = "1"\n$env:B = "2"'),
        ("export API_KEY=<your key>", '$env:API_KEY = "<your key>"'),
        ('export PATH="$HOME/bin:$PATH"', '$env:PATH = "$HOME/bin;${env:PATH}"'),
        (r'export PRICE="\$5"', "$env:PRICE = '$5'"),
        ('export PRICE="$HOME/bin"', '$env:PRICE = "$HOME/bin"'),
        ("export URL=http://localhost:3000", '$env:URL = "http://localhost:3000"'),
        ("export NOW=$(date)", '$env:NOW = "value"'),
        ("export $(cat .env | xargs)", '$env:NAME = "value"'),
    ],
)
def test_flags(command, expected):
    assert suggestions("export", command) == [expected]


@pytest.mark.parametrize("command", ["npm run export", "docker export app", "export -p"])
def test_leaves_alone(command):
    assert suggestions("export", command) == []
