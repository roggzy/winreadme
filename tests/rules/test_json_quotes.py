import pytest
from helpers import findings, notes, suggestions

VARIABLE_NOTE = (
    r"""PowerShell doesn't know \" inside double quotes. Write \`" there, and $env:NAME for $NAME"""
)


@pytest.mark.parametrize(
    "command, expected",
    [
        (
            """curl.exe -d '{"name":"Ada"}' http://localhost:3000""",
            r"""curl.exe -d '{\"name\":\"Ada\"}' http://localhost:3000""",
        ),
        ("""node send.js '["a", "b"]'""", r"""node send.js '[\"a\", \"b\"]'"""),
        (r"""node a.js '{"a":"say \"hi\""}'""", r"""node a.js '{ \"a\":\"say \\\"hi\\\"\"}'"""),
        ("""node a.js --data='{"a":1}'""", r"""node a.js --data='{\"a\":1}'"""),
        # A space between the quotes needs one outside of them.
        (
            """node a.js '{"name":"Ada Lovelace"}'""",
            r"""node a.js '{ \"name\":\"Ada Lovelace\"}'""",
        ),
        ("""node a.js '["a b"]'""", r"""node a.js '[ \"a b\"]'"""),
        (
            """node a.js '{"name": "Ada Lovelace"}'""",
            r"""node a.js '{\"name\": \"Ada Lovelace\"}'""",
        ),
        ("""rg '[^" ]' a.txt""", r"""rg '[^\" ]' a.txt"""),
        # JSON in double quotes means the same as in single quotes.
        (
            r"""curl.exe -d "{\"name\":\"Ada\"}" localhost""",
            r"""curl.exe -d '{\"name\":\"Ada\"}' localhost""",
        ),
        (r"""node a.js --data="[\"a b\"]" -v""", r"""node a.js --data='[ \"a b\"]' -v"""),
        (r"""node a.js "{\"a\":\"it's\"}" """, r"""node a.js '{\"a\":\"it''s\"}'"""),
        (r"""node a.js "{\"a\":\"5\$\"}" """, r"""node a.js '{\"a\":\"5$\"}'"""),
        (r"""node a.js "{\"a\":\"x\\\"y\"}" """, r"""node a.js '{\"a\":\"x\\\"y\"}'"""),
        ("""node a.js "it's" '{"a":1}'""", r"""node a.js "it's" '{\"a\":1}'"""),
    ],
)
def test_flags(command, expected):
    assert suggestions("json-quotes", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        """echo '{"a":1}'""",
        "node a.js '{a: 1}'",
        r"""node a.js '{\"a\":1}'""",
        """node a.js "it's {'a': 1}" """,
        """git commit -m 'Say "hi"'""",
        """export DATA='{"a":1}'""",
        """DATA='{"a":1}'""",
        'node a.js "plain text"',
        'node a.js "{a: 1}"',
        r"""git commit -m "Say \"hi\"" """,
        r"""echo "{\"a\":1}" """,
        r"""export DATA="{\"a\":1}" """,
        r"""rg "[^\" ]" a.txt""",
    ],
)
def test_leaves_alone(command):
    assert suggestions("json-quotes", command) == []


@pytest.mark.parametrize(
    "command",
    [
        r"""node a.js "{\"name\":\"$NAME\"}" """,
        r"""node a.js "{\"name\":\"${NAME}\"}" """,
        r"""node a.js "{\"name\":\"$(whoami)\"}" """,
        r"""node a.js "{\"name\":\"`whoami`\"}" """,
        r"""node a.js "{\"name\":\""$NAME"\"}" """,
    ],
)
def test_a_variable_gets_a_note(command):
    assert suggestions("json-quotes", command) == [""]
    assert notes("json-quotes", command) == [VARIABLE_NOTE]


def test_the_curl_rule_gives_the_note_too():
    (report,) = findings(r"""curl -d "{\"name\":\"$NAME\"}" localhost""")
    assert report.rule_id == "curl"
    assert report.note == VARIABLE_NOTE


def test_the_curl_suggestion_works_too():
    (report,) = findings("""curl -d '{"a":"b c"}' http://localhost:3000""")
    assert report.rule_id == "curl"
    assert report.suggestion == r"""curl.exe -d '{ \"a\":\"b c\"}' http://localhost:3000"""

    (report,) = findings(r"""curl -d "{\"a\":1}" http://localhost:3000""")
    assert report.suggestion == r"""curl.exe -d '{\"a\":1}' http://localhost:3000"""
