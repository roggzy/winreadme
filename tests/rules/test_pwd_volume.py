import pytest
from helpers import suggestions


@pytest.mark.parametrize(
    "command",
    [
        "docker run -v $PWD:/app node",
        "docker run -v $(pwd):/app node",
        'docker run -v "$PWD:/app" node',
    ],
)
def test_flags(command):
    assert suggestions("pwd-volume", command) == ['docker run -v "${PWD}:/app" node']


def test_keeps_the_rest_of_the_word():
    assert suggestions("pwd-volume", "podman run --volume=$PWD:/app:ro -v $(pwd)/src:/src node") == [
        'podman run "--volume=${PWD}:/app:ro" -v "${PWD}/src:/src" node'
    ]


@pytest.mark.parametrize(
    "command",
    [
        'docker run -v "${PWD}:/app" node',
        'docker run -v "$(pwd):/app" node',
        "docker run -v ${PWD}:/app node",
        "docker run -v $PWD/src:/app node",
        "docker run -v data:/app node",
        "echo $(pwd)",
    ],
)
def test_leaves_alone(command):
    assert suggestions("pwd-volume", command) == []
