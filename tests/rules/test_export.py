import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("export API_KEY=abc", '$env:API_KEY = "abc"'),
        ("export GOPATH=~/go", '$env:GOPATH = "$HOME/go"'),
        ('export A="~/go"', '$env:A = "~/go"'),
        ("export A='~/go'", "$env:A = '~/go'"),
        ("export A=~user/go", '$env:A = "~user/go"'),
        ("export A=tmp/~/go", '$env:A = "tmp/~/go"'),
        ('export API_KEY="a b"', '$env:API_KEY = "a b"'),
        ("export API_KEY='a b'", "$env:API_KEY = 'a b'"),
        (r'export PRICE="\$5"', '$env:PRICE = "`$5"'),
        (r"export PRICE=\$5", '$env:PRICE = "`$5"'),
        (r"export PRICE='\$5'", r"$env:PRICE = '\$5'"),
        ('export DIR="$HOME/bin"', '$env:DIR = "$HOME/bin"'),
        (r'export NOTE="\$HOME costs \$5 in $HOME"', '$env:NOTE = "`$HOME costs `$5 in $HOME"'),
        (r'export DIR="\\$HOME"', r'$env:DIR = "\$HOME"'),
        (r'export DIR="\\\$HOME"', r'$env:DIR = "\`$HOME"'),
        ("export A=1 B=2", '$env:A = "1"\n$env:B = "2"'),
        ("export API_KEY=<your key>", '$env:API_KEY = "<your key>"'),
        ('export PATH="$HOME/bin:$PATH"', '$env:PATH = "$HOME/bin;${env:PATH}"'),
        ("export URL=http://localhost:3000", '$env:URL = "http://localhost:3000"'),
        ("export API_PATH=https://example.com/v1", '$env:API_PATH = "https://example.com/v1"'),
        ('export API_PATH="http://localhost:8080"', '$env:API_PATH = "http://localhost:8080"'),
        ("export REPO_PATH=git+ssh://host:2222/repo", '$env:REPO_PATH = "git+ssh://host:2222/repo"'),
        ("export PATH=/bin://server/share:/lib", '$env:PATH = "/bin;//server/share;/lib"'),
        ("export NOW=$(date)", '$env:NOW = "value"'),
        ("export $(cat .env | xargs)", '$env:NAME = "value"'),
    ],
)
def test_flags(command, expected):
    assert suggestions("export", command) == [expected]


@pytest.mark.parametrize("command", ["npm run export", "docker export app", "export -p"])
def test_leaves_alone(command):
    assert suggestions("export", command) == []
