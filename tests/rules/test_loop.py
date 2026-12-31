import pytest
from helpers import findings, notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("for i in 1 2 3; do echo $i; done", "foreach ($i in 1, 2, 3) { echo $i }"),
        ("for f in a.md b.md; do cat $f; done", 'foreach ($f in "a.md", "b.md") { cat $f }'),
        ("for i in 0 1 10 01 007; do echo $i; done", 'foreach ($i in 0, 1, 10, "01", "007") { echo $i }'),
        ("for F in a b; do cat $F; done", 'foreach ($F in "a", "b") { cat $F }'),
    ],
)
def test_flags(command, expected):
    assert suggestions("loop", command) == [expected]


@pytest.mark.parametrize(
    "command, note",
    [
        ("for f in *.md; do cat $f; done", "foreach ($name in $items)"),
        ("for i in 1 2; do cat $i.txt; done", "foreach ($name in $items)"),
        ("for i in 1 2; do echo $HOME; done", "foreach ($name in $items)"),
        ("for i in a b; do touch $i; done", "foreach ($name in $items)"),
        ("for i in a b; do rm -rf $i; done", "foreach ($name in $items)"),
        ("while true; do npm test; done", "while (condition)"),
        ("until curl localhost; do sleep 1; done", "while (condition)"),
    ],
)
def test_gives_advice_for_anything_harder(command, note):
    assert suggestions("loop", command) == [""]
    assert note in notes("loop", command)[0]


@pytest.mark.parametrize("start", ["for i in 1 2 3; do", "for i in 1 2 3\ndo", "while true; do"])
def test_reports_several_lines_once_on_the_first(start):
    reports = findings(f"echo start\n{start}\n  echo hi\ndone")
    assert [(f.rule_id, f.line) for f in reports] == [("loop", 3)]


@pytest.mark.parametrize(
    "command", ["echo 'for i in 1 2; do ls; done'", "npm run for in", "git log --while x"]
)
def test_leaves_alone(command):
    assert suggestions("loop", command) == []
