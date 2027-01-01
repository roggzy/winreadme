import pytest
from helpers import findings, notes, suggestions

from winreadme.checker import check_text

EXPECTED_NOTE = "Use Push-Location <folder> instead of cd <folder>, then go back with Pop-Location"


@pytest.mark.parametrize(
    ("command", "expected_found"),
    [
        ("cd -", "cd -"),
        ("cd  -", "cd  -"),
        ("cd - && ls", "cd -"),
        ("cd -; pwd", "cd -"),
        ("cd - # go back", "cd -"),
    ],
)
def test_flags(command, expected_found):
    matches = [f for f in findings(command) if f.rule_id == "cd-previous"]
    assert len(matches) == 1
    assert matches[0].found == expected_found
    assert matches[0].suggestion == ""
    assert matches[0].note == EXPECTED_NOTE


@pytest.mark.parametrize(
    "command",
    [
        "cd ..",
        "cd my-app",
        "cd",
        "cd -P app",
        "cd -L app",
        "cd -- -",
        "cd \"-\"",
        "cd -/sub",
        "cd -app",
        "echo cd -",
        "echo \"cd -\"",
        "mkdir -p foo && cd foo",
    ],
)
def test_leaves_alone(command):
    assert suggestions("cd-previous", command) == []
    assert notes("cd-previous", command) == []


def test_unlabeled_block_is_flagged():
    matches = check_text("```\ncd -\n```\n")
    assert [m.rule_id for m in matches] == ["cd-previous"]
    assert matches[0].suggestion == ""
    assert matches[0].note == EXPECTED_NOTE


def test_composition_with_and_operator_and_touch():
    matches = findings("cd - && touch .env")
    by_rule = {m.rule_id: m for m in matches}
    assert set(by_rule) == {"and-operator", "cd-previous", "touch"}
    assert by_rule["cd-previous"].suggestion == ""
    assert by_rule["and-operator"].suggestion == "cd -\nNew-Item -ItemType File .env"
    assert "Change \"cd -\" too, see cd-previous" in by_rule["and-operator"].note


def test_composition_keeps_quoted_data_and_flags_command():
    matches = findings("echo \"cd -\" && cd -")
    cd_matches = [m for m in matches if m.rule_id == "cd-previous"]
    assert len(cd_matches) == 1
    assert cd_matches[0].found == "cd -"
    and_match = next(m for m in matches if m.rule_id == "and-operator")
    assert and_match.suggestion == "echo \"cd -\"\ncd -"
    assert "Change \"cd -\" too, see cd-previous" in and_match.note


def test_powershell_block_and_ignore_comment():
    assert findings("cd -", language="powershell") == []
    ignored = check_text("<!-- winreadme: ignore cd-previous -->\n```bash\ncd -\n```\n")
    assert ignored == []
