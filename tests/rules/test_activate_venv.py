import pytest
from helpers import notes, suggestions


@pytest.mark.parametrize(
    "command, expected",
    [
        ("source venv/bin/activate", r"venv\Scripts\Activate.ps1"),
        ("source bin/activate", r"Scripts\Activate.ps1"),
        ("source venv/bin/activate.fish", r"venv\Scripts\Activate.ps1"),
        (". bin/activate.fish", r"Scripts\Activate.ps1"),
        ('source "my env/bin/activate.fish"', r'& "my env\Scripts\Activate.ps1"'),
        ("source ./env/bin/activate", r".\env\Scripts\Activate.ps1"),
        (". .venv/bin/activate", r".venv\Scripts\Activate.ps1"),
        ('source "venv/bin/activate"', r"venv\Scripts\Activate.ps1"),
        ("python -m venv venv && source venv/bin/activate", r"venv\Scripts\Activate.ps1"),
    ],
)
def test_flags(command, expected):
    assert suggestions("activate-venv", command) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "source ~/.bashrc",
        "source activate",
        "source mybin/activate",
        "source venv/bin/activate.fish.bak",
        "conda activate app",
    ],
)
def test_leaves_alone(command):
    assert suggestions("activate-venv", command) == []


def test_activation_with_spaces():
    assert suggestions("activate-venv", 'source "my env/bin/activate"') == [
        r'& "my env\Scripts\Activate.ps1"'
    ]


@pytest.mark.parametrize("command", [
    "source $VENV/bin/activate",
    "source ${VENV}/bin/activate",
    'source "$HOME/my env/bin/activate"',
])
def test_variable_paths_get_advice_instead_of_a_command(command):
    assert suggestions("activate-venv", command) == [""]
    assert notes("activate-venv", command)[0]
