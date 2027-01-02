import pytest
from helpers import findings, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        (
            'echo "Something went wrong" >&2',
            '[Console]::Error.WriteLine("Something went wrong")',
        ),
        (
            'echo "Something went wrong" 1>&2',
            '[Console]::Error.WriteLine("Something went wrong")',
        ),
        (
            "echo 'Something went wrong' >&2",
            "[Console]::Error.WriteLine('Something went wrong')",
        ),
        (
            "echo Something went wrong >&2",
            '[Console]::Error.WriteLine("Something went wrong")',
        ),
        (
            'echo "Something went wrong">&2',
            '[Console]::Error.WriteLine("Something went wrong")',
        ),
        (
            'echo "Something went wrong" >& 2',
            '[Console]::Error.WriteLine("Something went wrong")',
        ),
        (
            '>&2 echo "Something went wrong"',
            '[Console]::Error.WriteLine("Something went wrong")',
        ),
        (
            '1>&2 echo "Something went wrong"',
            '[Console]::Error.WriteLine("Something went wrong")',
        ),
        ("echo >&2", "[Console]::Error.WriteLine()"),
        ('echo "a > b" >&2', '[Console]::Error.WriteLine("a > b")'),
        ('echo "" >&2', '[Console]::Error.WriteLine("")'),
        ('echo "*.txt" >&2', '[Console]::Error.WriteLine("*.txt")'),
        ("echo '~/err' >&2", "[Console]::Error.WriteLine('~/err')"),
        ('echo "{a,b}" >&2', '[Console]::Error.WriteLine("{a,b}")'),
    ],
)
def test_flags_echo(command, expected):
    assert suggestions("stderr-redirect", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        'printf "err\\n" >&2',
        "ls missing >&2",
        "mytool --check 1>&2",
        'echo -n "err" >&2',
        'echo "failed: $REASON" >&2',
        'echo "a" "b" >&2',
        'echo "a\\"b" >&2',
        'echo "err" >&2 >out.txt',
        'echo "err" >&2 1>&2',
        'sudo echo "err" >&2',
        "1>&2",
        "echo *.txt >&2",
        "echo file?.txt >&2",
        "echo [ab].txt >&2",
        "echo ~/err >&2",
        "echo ~ >&2",
        "echo a=~/err >&2",
        "echo {a,b} >&2",
        "echo {1..3} >&2",
        "echo err {a,b} >&2",
    ],
)
def test_note_only_when_not_simple_echo(command):
    matches = [f for f in findings(command) if f.rule_id == "stderr-redirect"]
    assert len(matches) == 1
    assert matches[0].suggestion == ""
    assert "Write-Error" in matches[0].note


@pytest.mark.parametrize(
    "command",
    [
        'echo "err" 2>&1',
        'echo "Something went wrong >&2"',
        "echo 'Something went wrong >&2'",
        'echo "1>&2"',
        r"echo err\>&2",
        'echo "err" >&20',
        'echo "err" 2>&2',
        'echo "err" 12>&2',
        'echo "err" &>>2',
        'echo "err" >>&2',
        'echo "err" # >&2',
    ],
)
def test_leaves_alone(command):
    assert [f for f in findings(command) if f.rule_id == "stderr-redirect"] == []


def test_combined_with_and_operator():
    found = findings('echo "bad" >&2 && exit 1')
    by_rule = {f.rule_id: f for f in found}
    assert "and-operator" in by_rule
    assert by_rule["stderr-redirect"].suggestion == '[Console]::Error.WriteLine("bad")'


def test_echo_stderr_does_not_trigger_echo_to_file_or_dev_null():
    found = findings('echo "Something went wrong" >&2')
    assert [f.rule_id for f in found] == ["stderr-redirect"]
