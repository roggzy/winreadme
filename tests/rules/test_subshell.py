import pytest
from helpers import findings, suggestions


def test_reports_the_whole_subshell_once():
    command = "(cd app && npm install)"
    (finding,) = findings(command)
    assert finding.rule_id == "subshell"
    assert finding.found == command
    assert finding.suggestion == "Push-Location app\nnpm install\nPop-Location"
    assert "If Push-Location fails" in finding.note


@pytest.mark.parametrize("folder", ["./packages/app", "'my app'", '"my app"'])
def test_keeps_the_folder_and_arguments(folder):
    assert suggestions("subshell", f"( cd {folder}&&npm run build )") == [
        f"Push-Location {folder}\nnpm run build\nPop-Location"
    ]


@pytest.mark.parametrize(
    "command",
    [
        "echo $(date)",
        "echo '(cd app && npm install)'",
        "cd app && npm install",
        "(cd app)",
        "(cd app || npm install)",
        "(cd app && npm install && npm test)",
        "(cd app && npm install) | cat",
        "(cd app && npm test; exit)",
        "(cd app && cd other)",
        "(cd app && cat -n log.txt)",
        "(cd app && cat a.txt b.txt)",
        "(cd app && cat /etc/hosts)",
        "(cd app && echo hello world)",
        "(cd app && python /tmp/build.py)",
        "(cd app && ./install.sh)",
        "(cd my app && npm install)",
        "(cd - && npm install)",
        "(cd apps/* && npm install)",
        '(cd "$HOME/app" && npm install)',
        "(cd '$(date)' && npm install)",
        "(cd app && echo $(date))",
        "(cd app && npm test > log)",
        "(cd app && npm test & echo ok)",
    ],
)
def test_leaves_alone(command):
    assert suggestions("subshell", command) == []
