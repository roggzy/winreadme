import pytest
from helpers import findings, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("curl.exe $API_URL", "curl.exe $env:API_URL"),
        ("curl.exe ${API_URL}/users", "curl.exe ${env:API_URL}/users"),
        ("node $NAME.js", 'node "${env:NAME}.js"'),
        ('node a.js "$API_URL/users"', 'node a.js "$env:API_URL/users"'),
        ('node a.js "$DB_HOST:$DB_PORT"', 'node a.js "${env:DB_HOST}:$env:DB_PORT"'),
        ("""node a.js "it's $NAME" '$NAME'""", """node a.js "it's $env:NAME" '$NAME'"""),
    ],
)
def test_flags(command, expected):
    assert suggestions("no-env-prefix", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "ls $HOME",
        "ls $PWD/docs",
        "echo $env:API_URL",
        "echo '$API_URL'",
        r"echo \$API_URL",
        "echo $name",
        "echo $Name",
        "echo $1",
        "echo ${NAME:-x}",
        "for FILE in a b; do cat $FILE; done",
        "for FILE in a b; do\n  cat $FILE\ndone",
        "cat a.txt | while read -r LINE; do echo $LINE; done",
        "npm start",
    ],
)
def test_leaves_alone(command):
    assert suggestions("no-env-prefix", command) == []


def test_flags_other_names_in_a_loop():
    command = "for FILE in a b; do node $FILE $MODE; done"
    assert suggestions("no-env-prefix", command) == ["do node $FILE $env:MODE"]


def test_other_rules_cover_setting_a_variable():
    assert [f.rule_id for f in findings('export PATH="$PATH:/x"')] == ["export"]
    assert [f.rule_id for f in findings("A=$ONE npm start")] == ["inline-variable"]
