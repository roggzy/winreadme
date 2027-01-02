import pytest
from helpers import findings, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("mkdir -p src/{api,web}", "mkdir src/api, src/web"),
        ("mkdir src/{api,web}", "mkdir src/api, src/web"),
        ("mkdir -p src/{api,web}/lib", "mkdir src/api/lib, src/web/lib"),
    ],
)
def test_flags(command, expected):
    assert suggestions("mkdir-braces", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        'mkdir -p "src/{api,web}"',
        "mkdir -p 'src/{api,web}'",
        "mkdir -p ${NAME}",
        "mkdir -p src/api",
        "mkdir -m 700 src/{api,web}",
    ],
)
def test_leaves_alone(command):
    assert suggestions("mkdir-braces", command) == []


@pytest.mark.parametrize(
    "rule_id, command, expected",
    [
        ("touch", "touch src/{a,b}.txt", "New-Item -ItemType File src/a.txt, src/b.txt"),
        ("rm-force", "rm -rf {dist,build}", "Remove-Item -Recurse -Force dist, build"),
        ("rm-force", "rm -f old.{log,tmp} other", "Remove-Item -Force old.log, old.tmp, other"),
        ("touch", 'touch "{a,b}"', 'New-Item -ItemType File "{a,b}"'),
        ("rm-force", "rm -f 'file{1..3}'", "Remove-Item -Force 'file{1..3}'"),
        ("mkdir-braces", "mkdir {a,b}/{x,y}", "mkdir a/x, a/y, b/x, b/y"),
    ],
)
def test_brace_lists(rule_id, command, expected):
    assert suggestions(rule_id, command) == [expected]


@pytest.mark.parametrize("command", ["touch file{1..3}.txt", "rm -rf old {a..z}", "mkdir dir{1..9..2}"])
def test_range_gives_advice_instead_of_a_partial_command(command):
    (finding,) = findings(command)
    assert not finding.suggestion
    assert "comma" in finding.note


def test_several_folders_do_not_produce_a_second_unexpanded_suggestion():
    assert [f.suggestion for f in findings("mkdir -p logs src/{api,web}")] == ["mkdir logs, src/api, src/web"]


@pytest.mark.parametrize("path", ["{a,b}" * 9, "{old,-flags}", 'old/{"a,b",c}'])
def test_no_partial_removal_for_ambiguous_or_large_expansions(path):
    (finding,) = findings(f"rm -rf keep-this-together {path}")
    assert not finding.suggestion
    assert finding.note
