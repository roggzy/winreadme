import pytest
from helpers import findings, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("npm test || echo failed", "npm test\nif (-not $?) { echo failed }"),
        (
            "a || b || c",
            "a\nif (-not $?) { b }\nif (-not $?) { c }",
        ),
        ("cat a | sort || echo failed", ""),
        ("a && b || c", ""),
        ("npm test ||", ""),
        # Windows has no "true" command to put in the guard.
        ("npm test || true", ""),
        ("|| echo failed", ""),
    ],
)
def test_flags(command, expected):
    assert suggestions("or-operator", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "npm test",
        'docker run app sh -c "npm test || echo failed"',
        "echo 'a || b'",
        "npm test && echo done",
    ],
)
def test_leaves_alone(command):
    assert suggestions("or-operator", command) == []


def test_mixed_and_or_reports_only_or_with_note():
    found = findings("a && b || c")
    assert [f.rule_id for f in found] == ["or-operator"]
    assert found[0].suggestion == ""
    assert "&&" in found[0].note and "||" in found[0].note


def test_includes_fixes_from_other_rules():
    assert suggestions("or-operator", "touch a.txt || echo failed") == [
        "New-Item -ItemType File a.txt\nif (-not $?) { echo failed }"
    ]
    assert suggestions("or-operator", "npm test || touch failed.txt") == [
        "npm test\nif (-not $?) { New-Item -ItemType File failed.txt }"
    ]


def test_no_suggestion_when_first_command_has_no_windows_equivalent():
    # chmod is skipped on Windows, so the fallback has nothing to guard.
    assert suggestions("or-operator", "chmod +x run.sh || echo not-available") == [""]


def test_no_suggestion_when_a_step_has_no_windows_equivalent():
    # A missing suggestion is not permission to silently drop the step,
    # wherever it sits in the chain.
    for command in [
        "npm test || chmod +x fix.sh",
        "a || chmod +x fix.sh || echo failed",
        "sudo -u runner npm test || echo failed",
        "npm test || sudo -u runner npm test",
        "npm test || sudo -u runner run.sh || echo failed",
    ]:
        assert suggestions("or-operator", command) == [""], command
        found = [f for f in findings(command) if f.rule_id == "or-operator"]
        assert "no Windows equivalent" in found[0].note, command


def test_does_not_rewrite_quoted_text():
    assert suggestions("or-operator", 'echo "touch a.txt" || touch a.txt') == [
        'echo "touch a.txt"\nif (-not $?) { New-Item -ItemType File a.txt }'
    ]


def test_no_suggestion_for_grouped_fallback():
    command = "npm test || (echo failed && exit 1)"
    assert suggestions("or-operator", command) == [""]
    found = [f for f in findings(command) if f.rule_id == "or-operator"]
    assert "||" in found[0].note


def test_quoted_operators_in_fallback_still_translate():
    assert suggestions("or-operator", 'npm test || echo "x && y"') == [
        'npm test\nif (-not $?) { echo "x && y" }'
    ]
