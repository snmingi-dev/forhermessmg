"""Spreadsheet expected-output verification helpers.

Report-only helper inspired by Spreadsheet-RL benchmark discipline: compare an
actual CSV/XLSX artifact against an expected artifact and return concrete cell
or formula diffs without starting an RL training stack.
"""

from __future__ import annotations

import csv
import math
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree as ET


@dataclass(frozen=True)
class SpreadsheetDifference:
    kind: str
    address: str
    expected: str | None
    actual: str | None


@dataclass(frozen=True)
class SpreadsheetVerificationReport:
    ok: bool
    format: str
    differences: list[SpreadsheetDifference]
    summary: str


_NS = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def verify_spreadsheet_against_expected(
    expected_path: str | Path,
    actual_path: str | Path,
    *,
    max_differences: int = 50,
) -> SpreadsheetVerificationReport:
    """Compare CSV or XLSX files and return a compact verification report."""
    expected = Path(expected_path)
    actual = Path(actual_path)
    fmt = _detect_format(expected, actual)
    max_differences = max(1, int(max_differences or 50))

    if fmt == "csv":
        diffs = _compare_csv(expected, actual, max_differences=max_differences)
    elif fmt == "xlsx":
        diffs = _compare_xlsx(expected, actual, max_differences=max_differences)
    else:
        raise ValueError(f"unsupported spreadsheet format: {expected.suffix} vs {actual.suffix}")

    ok = not diffs
    summary = "spreadsheets match" if ok else f"{len(diffs)} differences found"
    return SpreadsheetVerificationReport(ok=ok, format=fmt, differences=diffs, summary=summary)


def _detect_format(expected: Path, actual: Path) -> str:
    suffixes = {expected.suffix.lower(), actual.suffix.lower()}
    if suffixes <= {".csv"}:
        return "csv"
    if suffixes <= {".xlsx"}:
        return "xlsx"
    return "unknown"


def _read_csv(path: Path) -> list[list[str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as fh:
        return [list(row) for row in csv.reader(fh)]


def _compare_csv(expected: Path, actual: Path, *, max_differences: int) -> list[SpreadsheetDifference]:
    left = _read_csv(expected)
    right = _read_csv(actual)
    diffs: list[SpreadsheetDifference] = []
    row_count = max(len(left), len(right))
    for r in range(row_count):
        lrow = left[r] if r < len(left) else []
        rrow = right[r] if r < len(right) else []
        col_count = max(len(lrow), len(rrow))
        for c in range(col_count):
            lv = lrow[c] if c < len(lrow) else None
            rv = rrow[c] if c < len(rrow) else None
            if lv != rv:
                diffs.append(
                    SpreadsheetDifference(
                        kind="cell",
                        address=f"R{r + 1}C{c + 1}",
                        expected=lv,
                        actual=rv,
                    )
                )
                if len(diffs) >= max_differences:
                    return diffs
    return diffs


def _compare_xlsx(expected: Path, actual: Path, *, max_differences: int) -> list[SpreadsheetDifference]:
    left = _read_xlsx_cells(expected)
    right = _read_xlsx_cells(actual)
    diffs: list[SpreadsheetDifference] = []
    for key in sorted(set(left) | set(right)):
        lcell = left.get(key, {})
        rcell = right.get(key, {})
        for kind in ("formula", "value"):
            lv = lcell.get(kind)
            rv = rcell.get(kind)
            if not _same_cell_value(lv, rv):
                diffs.append(
                    SpreadsheetDifference(
                        kind=kind,
                        address=key,
                        expected=lv,
                        actual=rv,
                    )
                )
                if len(diffs) >= max_differences:
                    return diffs
    return diffs


def _same_cell_value(left: str | None, right: str | None) -> bool:
    if left == right:
        return True
    # Avoid noisy diffs for equivalent numeric XML serializations.
    try:
        if left is not None and right is not None:
            return math.isclose(float(left), float(right), rel_tol=0, abs_tol=0)
    except (TypeError, ValueError):
        return False
    return False


def _read_xlsx_cells(path: Path) -> dict[str, dict[str, str]]:
    cells: dict[str, dict[str, str]] = {}
    with zipfile.ZipFile(path) as z:
        shared_strings = _read_shared_strings(z)
        sheet_names = sorted(name for name in z.namelist() if name.startswith("xl/worksheets/") and name.endswith(".xml"))
        for sheet in sheet_names:
            root = ET.fromstring(z.read(sheet))
            for cell in root.findall(".//x:c", _NS):
                ref = cell.attrib.get("r")
                if not ref:
                    continue
                address = f"{sheet}!{ref}"
                record: dict[str, str] = {}
                formula = cell.find("x:f", _NS)
                if formula is not None and formula.text is not None:
                    record["formula"] = formula.text
                value = cell.find("x:v", _NS)
                if value is not None and value.text is not None:
                    raw = value.text
                    if cell.attrib.get("t") == "s":
                        try:
                            raw = shared_strings[int(raw)]
                        except (ValueError, IndexError):
                            pass
                    record["value"] = raw
                if record:
                    cells[address] = record
    return cells


def _read_shared_strings(z: zipfile.ZipFile) -> list[str]:
    try:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    strings: list[str] = []
    for si in root.findall("x:si", _NS):
        parts: Iterable[ET.Element] = si.findall(".//x:t", _NS)
        strings.append("".join(part.text or "" for part in parts))
    return strings
