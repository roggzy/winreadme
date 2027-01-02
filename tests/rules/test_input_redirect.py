import pytest
from helpers import notes, suggestions

SUGGESTION = "Get-Content schema.sql | mysql app"
NOTE = "Check text that isn't English, because piping can change special characters"


@pytest.mark.parametrize(
    "command, expected",
    [
        ("mysql app < schema.sql", SUGGESTION),
        ("mysql app <schema.sql", SUGGESTION),
        ("mysql app 0< schema.sql", SUGGESTION),
        ('mysql app < "my schema.sql"', 'Get-Content "my schema.sql" | mysql app'),
        ("mysql app < schema.sql > out.sql", "Get-Content schema.sql | mysql app > out.sql"),
        ("sort < names.txt", "Get-Content names.txt | sort"),
        ("mysql app < schema.sql 2>errors.log", f"{SUGGESTION} 2>errors.log"),
        ("mysql app < schema.sql 2> errors.log", f"{SUGGESTION} 2> errors.log"),
        ("mysql app < schema.sql 2>>errors.log", f"{SUGGESTION} 2>>errors.log"),
        ("mysql app < schema.sql 2>&1", f"{SUGGESTION} 2>&1"),
        ("mysql app <schema.sql 2>&1", f"{SUGGESTION} 2>&1"),
        ("mysql app < schema.sql > out.sql 2>&1", f"{SUGGESTION} > out.sql 2>&1"),
    ],
)
def test_flags(command, expected):
    assert suggestions("input-redirect", command) == [expected]


def test_note_about_special_characters():
    assert notes("input-redirect", "mysql app < schema.sql") == [NOTE]


@pytest.mark.parametrize(
    "command",
    [
        "mysql app <your key>",
        "mysql app < your key>",
        "mysql --password=<your key>",
        "curl -H token:<API_KEY>",
        "cat <path/to/schema.sql>",
        "git clone <your repo>",
        "git clone <your repo> 2>errors.log",
        "npm start <option 2>",
        "npm start < option 2>",
        "npm start <option 2>.json",
        'echo "< schema.sql"',
        "echo '< schema.sql'",
        "mysql app <<EOF",
        "mysql app <<< schema.sql",
        "diff <(sort a) <(sort b)",
        "mysql app",
        "mysql app > schema.sql",
        "mysql app # < schema.sql",
    ],
)
def test_leaves_alone(command):
    assert suggestions("input-redirect", command) == []
