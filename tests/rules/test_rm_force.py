import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("rm -rf node_modules", "Remove-Item -Recurse -Force node_modules"),
        ("rm -fr dist build", "Remove-Item -Recurse -Force dist, build"),
        ("rm -r -f dist", "Remove-Item -Recurse -Force dist"),
        ("rm -f app.log", "Remove-Item -Force app.log"),
        ("rm --recursive --force dist", "Remove-Item -Recurse -Force dist"),
        ("rm -r --force dist", "Remove-Item -Recurse -Force dist"),
        ("rm --recursive -f dist", "Remove-Item -Recurse -Force dist"),
        ("rm --force app.log", "Remove-Item -Force app.log"),
    ],
)
def test_flags(command, expected):
    assert suggestions("rm-force", command) == [expected]


@pytest.mark.parametrize("command", ["rm app.log", "rm -r dist", "rm --recursive dist", "rm --help", "docker rm -f app", "git rm -rf x"])
def test_leaves_alone(command):
    assert suggestions("rm-force", command) == []
