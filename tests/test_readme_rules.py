"""Keep the README rule table in sync with the built-in rules."""

from pathlib import Path

from winreadme.rules import load_rules


def test_readme_rule_table_matches_loaded_rules():
    readme = Path(__file__).resolve().parents[1] / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines()
    table_start = next(
        (index for index, line in enumerate(lines) if line.strip() == "| Rule | Example | Use in PowerShell |"),
        None,
    )
    assert table_start is not None, "README rules table not found"

    table_lines = []
    for line in lines[table_start:]:
        if not line.strip().startswith("|"):
            break
        table_lines.append(line)

    table_rules = {
        cells[0].strip().strip("`")
        for line in table_lines[2:]
        if len(cells := line.strip().strip("|").split("|")) >= 3
    }
    loaded_rules = {rule.id for rule in load_rules()}

    missing_from_table = loaded_rules - table_rules
    unknown_in_table = table_rules - loaded_rules
    assert not missing_from_table and not unknown_in_table, (
        f"README rules table mismatch: missing from table: {sorted(missing_from_table)}; "
        f"unknown in table: {sorted(unknown_in_table)}"
    )
