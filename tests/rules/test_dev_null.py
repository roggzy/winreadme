import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("npm test 2>/dev/null", "npm test 2>$null"),
        ("npm test > /dev/null", "npm test > $null"),
        ("echo ok >>/dev/null", "echo ok >>$null"),
        ("npm test >/dev/null 2>/dev/null", "npm test >$null 2>$null"),
        ('echo ">/dev/null" >/dev/null', 'echo ">/dev/null" >$null'),
        ("npm test 2>/dev/null | more", "npm test 2>$null"),
        ("curl -s -o /dev/null https://example.com", "curl -s -o NUL https://example.com"),
        ("curl.exe -s -o /dev/null https://example.com", "curl.exe -s -o NUL https://example.com"),
        (
            "curl -s --output /dev/null https://example.com",
            "curl -s --output NUL https://example.com",
        ),
        (
            "curl.exe -s --output /dev/null https://example.com",
            "curl.exe -s --output NUL https://example.com",
        ),
        (
            "curl.exe -s --output=/dev/null https://example.com",
            "curl.exe -s --output=NUL https://example.com",
        ),
    ],
)
def test_flags(command, expected):
    assert suggestions("dev-null", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "echo /dev/null",
        "echo '2>/dev/null'",
        'echo "log > /dev/null here"',
        'npm test > "/dev/null"',
        r"echo \>/dev/null",
        "npm test > /dev/null.log",
        "npm test > /dev/null/file",
        "npm test 2>$null",
        "npm test # >/dev/null",
        "npm test &>/dev/null",
        "curl -o /dev/null.log https://example.com",
        "curl -o out.txt https://example.com",
        'curl -d "-o /dev/null" https://example.com',
        "wget -o /dev/null https://example.com",
        "echo curl -o /dev/null",
    ],
)
def test_leaves_alone(command):
    assert suggestions("dev-null", command) == []
