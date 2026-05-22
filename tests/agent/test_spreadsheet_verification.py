from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from agent.spreadsheet_verification import verify_spreadsheet_against_expected


def _write_minimal_xlsx(path: Path, formula: str = "SUM(A1:A2)", value: str = "3") -> None:
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "")
        z.writestr("xl/workbook.xml", "<workbook />")
        z.writestr(
            "xl/worksheets/sheet1.xml",
            f"""
            <worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
              <sheetData>
                <row r="1"><c r="A1"><v>1</v></c></row>
                <row r="2"><c r="A2"><v>2</v></c></row>
                <row r="3"><c r="A3"><f>{formula}</f><v>{value}</v></c></row>
              </sheetData>
            </worksheet>
            """,
        )


def test_csv_verification_reports_cell_diffs(tmp_path):
    expected = tmp_path / "expected.csv"
    actual = tmp_path / "actual.csv"
    expected.write_text("name,total\na,3\n", encoding="utf-8")
    actual.write_text("name,total\na,4\n", encoding="utf-8")

    report = verify_spreadsheet_against_expected(expected, actual)

    assert report.ok is False
    assert report.format == "csv"
    assert report.differences[0].address == "R2C2"
    assert report.differences[0].expected == "3"
    assert report.differences[0].actual == "4"
    assert "1 differences" in report.summary


def test_xlsx_verification_detects_formula_changes(tmp_path):
    expected = tmp_path / "expected.xlsx"
    actual = tmp_path / "actual.xlsx"
    _write_minimal_xlsx(expected, formula="SUM(A1:A2)")
    _write_minimal_xlsx(actual, formula="AVERAGE(A1:A2)")

    report = verify_spreadsheet_against_expected(expected, actual)

    assert report.ok is False
    assert report.format == "xlsx"
    diff = report.differences[0]
    assert diff.address == "xl/worksheets/sheet1.xml!A3"
    assert diff.kind == "formula"
    assert diff.expected == "SUM(A1:A2)"
    assert diff.actual == "AVERAGE(A1:A2)"
