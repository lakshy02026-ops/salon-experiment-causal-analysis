"""Inventory CSV/Excel files and report descriptive data-quality checks."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xlsm"}
INVENTORY_COLUMNS = [
    "file_path",
    "file_type",
    "sheet_name",
    "rows",
    "columns",
    "exact_duplicate_rows",
    "column_names_json",
]


def _publication_safe_data_directory(resolved_data_dir: Path) -> str:
    """Return a project-relative directory or a neutral external-path label."""
    try:
        relative = resolved_data_dir.relative_to(PROJECT_ROOT.resolve())
    except ValueError:
        return "[EXTERNAL_DATA_DIRECTORY]"
    return relative.as_posix() or "."


def _read_tables(file_path: Path) -> list[tuple[str | None, pd.DataFrame]]:
    """Return each file as one table per CSV or Excel sheet."""
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return [(None, pd.read_csv(file_path))]

    with pd.ExcelFile(file_path) as workbook:
        return [
            (sheet_name, pd.read_excel(workbook, sheet_name=sheet_name))
            for sheet_name in workbook.sheet_names
        ]


def _audit_table(
    file_path: Path,
    data_dir: Path,
    sheet_name: str | None,
    frame: pd.DataFrame,
) -> tuple[dict[str, Any], dict[str, Any]]:
    column_names = [str(column) for column in frame.columns]
    duplicate_rows = int(frame.duplicated().sum())
    inventory_row = {
        "file_path": file_path.relative_to(data_dir).as_posix(),
        "file_type": file_path.suffix.lower().lstrip("."),
        "sheet_name": sheet_name,
        "rows": int(frame.shape[0]),
        "columns": int(frame.shape[1]),
        "exact_duplicate_rows": duplicate_rows,
        "column_names_json": json.dumps(column_names, ensure_ascii=False),
    }

    column_quality = []
    for column in frame.columns:
        missing_count = int(frame[column].isna().sum())
        column_quality.append(
            {
                "column_name": str(column),
                "inferred_dtype": str(frame[column].dtype),
                "missing_count": missing_count,
                "missing_percent": (
                    round(missing_count * 100 / len(frame), 4)
                    if len(frame)
                    else None
                ),
                "unique_non_null_values": int(frame[column].nunique(dropna=True)),
            }
        )

    audit_row = {
        **inventory_row,
        "column_quality": column_quality,
    }
    return inventory_row, audit_row


def build_audit(data_dir: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Inspect supported data files without modifying them."""
    resolved_data_dir = data_dir.resolve()
    if not resolved_data_dir.is_dir():
        raise NotADirectoryError(f"Data directory does not exist: {resolved_data_dir}")

    files = sorted(
        (
            path
            for path in resolved_data_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES
        ),
        key=lambda path: path.as_posix().lower(),
    )
    inventory_rows: list[dict[str, Any]] = []
    table_audits: list[dict[str, Any]] = []

    for file_path in files:
        for sheet_name, frame in _read_tables(file_path):
            inventory_row, audit_row = _audit_table(
                file_path, resolved_data_dir, sheet_name, frame
            )
            inventory_rows.append(inventory_row)
            table_audits.append(audit_row)

    summary = {
        "status": "completed" if files else "no_supported_data_files_found",
        "data_directory": _publication_safe_data_directory(resolved_data_dir),
        "supported_file_count": len(files),
        "table_count": len(table_audits),
        "source_files": [
            path.relative_to(resolved_data_dir).as_posix() for path in files
        ],
        "cleaning_actions_performed": [],
        "notes": [
            "Source files were read only and were not modified.",
            "Duplicate counts represent exact duplicate rows, not business-key duplicates.",
            "CSV missingness follows pandas default missing-value parsing.",
        ],
        "tables": table_audits,
    }
    return inventory_rows, summary


def write_reports(
    inventory_rows: list[dict[str, Any]],
    summary: dict[str, Any],
    output_dir: Path,
) -> None:
    """Write the inventory CSV and privacy-safe public JSON report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    inventory_path = output_dir / "dataset_inventory.csv"
    audit_path = output_dir / "data_audit_public.json"

    pd.DataFrame(inventory_rows, columns=INVENTORY_COLUMNS).to_csv(
        inventory_path, index=False
    )
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        **summary,
    }
    audit_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Inventory: {inventory_path}")
    print(f"Data audit: {audit_path}")
    print(
        f"Found {summary['supported_file_count']} supported file(s) "
        f"and {summary['table_count']} table(s)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inventory CSV/XLSX/XLSM files and summarize data quality."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "raw",
        help="Directory to scan recursively (default: data/raw).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "reports",
        help="Directory for generated audit reports (default: reports).",
    )
    args = parser.parse_args()

    inventory_rows, summary = build_audit(args.data_dir)
    write_reports(inventory_rows, summary, args.output_dir)


if __name__ == "__main__":
    main()
