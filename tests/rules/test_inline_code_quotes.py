import pytest
from helpers import notes, suggestions

RULE = "inline-code-quotes"


@pytest.mark.parametrize(
    "command, expected",
    [
        ('python -c \'print("hi")\'', 'python -c "print(\'hi\')"'),
        ('python3 -c \'print("hi")\'', 'python3 -c "print(\'hi\')"'),
        ('node -e \'console.log("hi")\'', 'node -e "console.log(\'hi\')"'),
        ('python -c \'print("hi", "there")\' --flag', 'python -c "print(\'hi\', \'there\')" --flag'),
    ],
)
def test_flags(command, expected):
    assert suggestions(RULE, command) == [expected]
    assert notes(RULE, command) == [""]


@pytest.mark.parametrize(
    "command",
    [
        'python -c "print(\'hi\')"',
        'node -e "console.log(\'hi\')"',
        "python -c 'print(1)'",
        "python script.py",
        "npm run python",
    ],
)
def test_leaves_alone(command):
    assert suggestions(RULE, command) == []
    assert notes(RULE, command) == []


@pytest.mark.parametrize(
    "command",
    [
        """python -c 'print("it's")'""",
        'python -c \'print("$HOME")\'',
        'node -e \'console.log("hi `date`")\'',
    ],
)
def test_note_instead_of_swap_when_code_has_special_characters(command):
    assert suggestions(RULE, command) == [""]
    assert notes(RULE, command)
