import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("head -n 20 app.log", "Get-Content app.log -TotalCount 20"),
        ("tail -n 20 app.log", "Get-Content app.log -Tail 20"),
        ("tail -f app.log", "Get-Content app.log -Wait"),
        ("head -20 app.log", "Get-Content app.log -TotalCount 20"),
        ("tail -20 app.log", "Get-Content app.log -Tail 20"),
    ],
)
def test_flags(command, expected):
    assert suggestions("head-tail", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "git log --tail",
        "docker logs --tail 20 app",
        "npm run head",
        "head -c 20 app.log",
    ],
)
def test_leaves_alone(command):
    assert suggestions("head-tail", command) == []
