import csv
import json
import subprocess
import sys
from pathlib import Path


def _write_csv(path: Path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def test_google_workspace_spreadsheet_verify_script_reports_csv_match(tmp_path):
    script = Path("skills/productivity/google-workspace/scripts/verify_spreadsheet.py")
    assert script.exists()

    expected = tmp_path / "expected.csv"
    actual = tmp_path / "actual.csv"
    _write_csv(expected, [["name", "score"], ["A", "10"]])
    _write_csv(actual, [["name", "score"], ["A", "10"]])

    proc = subprocess.run(
        [sys.executable, str(script), str(expected), str(actual), "--json"],
        check=True,
        text=True,
        capture_output=True,
    )

    data = json.loads(proc.stdout)
    assert data["passed"] is True
    assert data["diff_count"] == 0
