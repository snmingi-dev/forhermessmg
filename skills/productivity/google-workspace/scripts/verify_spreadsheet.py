#!/usr/bin/env python3
"""Verify a generated CSV/XLSX against an expected spreadsheet artifact.

Small Google Workspace skill wrapper around ``agent.spreadsheet_verification`` so
spreadsheet workflows can perform a post-condition check without importing
Hermes internals manually.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path


def _add_repo_root_to_path() -> None:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "agent" / "spreadsheet_verification.py").exists():
            sys.path.insert(0, str(parent))
            return


def main(argv: list[str] | None = None) -> int:
    _add_repo_root_to_path()
    from agent.spreadsheet_verification import verify_spreadsheet_against_expected  # type: ignore[import-not-found]

    parser = argparse.ArgumentParser(
        description="Compare an expected CSV/XLSX with an actual spreadsheet output."
    )
    parser.add_argument("expected", help="Expected CSV/XLSX path")
    parser.add_argument("actual", help="Actual CSV/XLSX path")
    parser.add_argument(
        "--max-differences",
        type=int,
        default=50,
        help="Maximum cell/formula differences to report (default: 50)",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args(argv)

    report = verify_spreadsheet_against_expected(
        args.expected,
        args.actual,
        max_differences=args.max_differences,
    )
    payload = {
        "passed": report.ok,
        "format": report.format,
        "summary": report.summary,
        "diff_count": len(report.differences),
        "differences": [asdict(diff) for diff in report.differences],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if report.ok else "FAIL"
        print(f"{status}: {report.summary} ({report.format})")
        for diff in report.differences[: args.max_differences]:
            print(
                f"- {diff.kind} {diff.address}: "
                f"expected={diff.expected!r} actual={diff.actual!r}"
            )
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
