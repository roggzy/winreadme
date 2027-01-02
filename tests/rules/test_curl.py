import pytest
from helpers import findings, notes, suggestions

INSTALL_NOTE = "Windows has no sh, so this installer command will not run"


@pytest.mark.parametrize(
    "command, expected",
    [
        ("curl -fsSL https://example.com/file", "curl.exe -fsSL https://example.com/file"),
        ("curl -o out.txt https://example.com/file", "curl.exe -o out.txt https://example.com/file"),
        ("curl -s -o /dev/null https://example.com", "curl.exe -s -o NUL https://example.com"),
        (
            "curl -s --output /dev/null https://example.com",
            "curl.exe -s --output NUL https://example.com",
        ),
        (
            "curl -fsSL -o ~/setup.py https://example.com/setup.py",
            "curl.exe -fsSL -o $HOME/setup.py https://example.com/setup.py",
        ),
        (
            "curl -s --output ~/setup.py https://example.com/setup.py",
            "curl.exe -s --output $HOME/setup.py https://example.com/setup.py",
        ),
        (
            "curl -s -o /dev/null --config ~/.curlrc https://example.com",
            "curl.exe -s -o NUL --config $HOME/.curlrc https://example.com",
        ),
        (
            "curl -s https://example.com > ~/page.html",
            "curl.exe -s https://example.com > ~/page.html",
        ),
        (
            "curl -s -o ~/out.txt < ~/in.txt",
            "curl.exe -s -o $HOME/out.txt < ~/in.txt",
        ),
        (
            'curl -s -d "~/a.txt" -o ~/a.txt https://example.com',
            'curl.exe -s -d "~/a.txt" -o $HOME/a.txt https://example.com',
        ),
        (
            """curl -s -o ~/out.json -d '{"path":"~/a"}' https://example.com""",
            r"""curl.exe -s -o $HOME/out.json -d '{\"path\":\"~/a\"}' https://example.com""",
        ),
        (
            "curl -s https://example.com/~/file?x=~/y",
            "curl.exe -s https://example.com/~/file?x=~/y",
        ),
        (
            "curl -s -d '$(echo ~/in.txt)' $(echo ~/arg.txt) https://example.com",
            "curl.exe -s -d '$(echo ~/in.txt)' $(echo ~/arg.txt) https://example.com",
        ),
        (
            "curl -s -o ~/a.txt 2> ~/err.txt",
            "curl.exe -s -o $HOME/a.txt 2> ~/err.txt",
        ),
        (
            'curl -s -H "X: >" ~/b.txt https://example.com',
            'curl.exe -s -H "X: >" $HOME/b.txt https://example.com',
        ),
        (
            'curl -s -d "a\\"b" -o ~/setup.py https://example.com',
            'curl.exe -s -d "a\\"b" -o $HOME/setup.py https://example.com',
        ),
        (
            """curl -s -o ~/out.json -d '{"a":"b c"}' https://example.com""",
            r"""curl.exe -s -o $HOME/out.json -d '{ \"a\":\"b c\"}' https://example.com""",
        ),
    ],
)
def test_flags(command, expected):
    assert suggestions("curl", command) == [expected]


def test_tilde_path_is_reported_once():
    reports = findings("curl -fsSL -o ~/setup.py https://example.com/setup.py")
    assert [r.rule_id for r in reports] == ["curl"]
    assert [r.suggestion for r in reports] == [
        "curl.exe -fsSL -o $HOME/setup.py https://example.com/setup.py"
    ]


def test_tilde_path_composes_with_and_operator():
    reports = findings("curl -fsSL -o ~/setup.py https://example.com/setup.py && python ~/setup.py")
    by_rule = {r.rule_id: r.suggestion for r in reports}
    assert by_rule["curl"] == "curl.exe -fsSL -o $HOME/setup.py https://example.com/setup.py"
    assert by_rule["tilde-path"] == "python $HOME/setup.py"
    assert by_rule["and-operator"] == (
        "curl.exe -fsSL -o $HOME/setup.py https://example.com/setup.py\n"
        "python $HOME/setup.py"
    )


@pytest.mark.parametrize(
    "command",
    [
        "curl -fsSL https://example.com/install.sh | sh",
        "curl https://example.com/install.sh | bash",
    ],
)
def test_installers_get_a_note(command):
    assert suggestions("curl", command) == [""]
    assert notes("curl", command) == [INSTALL_NOTE]


@pytest.mark.parametrize(
    "command",
    [
        "curl https://example.com",
        "curl.exe -fsSL https://example.com/file",
        "npm run curl",
    ],
)
def test_leaves_alone(command):
    assert suggestions("curl", command) == []
    assert notes("curl", command) == []
