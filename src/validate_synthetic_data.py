"""Validate generated synthetic datasets, including deterministic regeneration."""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd

from generate_synthetic_data import (
    APPOINTMENT_ROWS,
    CLIENT_COUNT,
    DATA_LABEL,
    DUPLICATE_ROWS,
    FILE_NAMES,
    PROJECT_ROOT,
    SEED,
    generate_data,
)


EXPECTED_COLUMNS = {
    "appointments.csv": [
        "appointment_id",
        "client_id",
        "outlet_id",
        "stylist_id",
        "service_id",
        "service_name",
        "booking_date",
        "appointment_date",
        "booking_type",
        "appointment_status",
        "revenue",
        "discount",
        "experiment_group",
        "is_repeat_visit",
        "customer_complaint_or_opt_out",
        "data_label",
    ],
    "outlets.csv": ["outlet_id", "outlet_name", "region_group", "data_label"],
    "stylists.csv": ["stylist_id", "outlet_id", "experience_band", "data_label"],
    "services.csv": [
        "service_id",
        "outlet_id",
        "service_category",
        "service_name",
        "canonical_service_name",
        "data_label",
    ],
    "product_sales.csv": [
        "sale_id",
        "product_id",
        "appointment_id",
        "outlet_id",
        "quantity",
        "unit_price",
        "sales_amount",
        "data_label",
    ],
    "experiment_assignments.csv": [
        "assignment_id",
        "client_id",
        "experiment_name",
        "assigned_group",
        "randomization_unit",
        "assignment_probability",
        "assignment_date",
        "data_label",
    ],
    "historical_did.csv": [
        "month",
        "outlet_id",
        "region_group",
        "treatment_region",
        "post_intervention",
        "intervention_active",
        "appointment_count",
        "no_show_count",
        "no_show_rate",
        "revenue_per_visit",
        "data_label",
    ],
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate(project_root: Path = PROJECT_ROOT) -> list[tuple[str, bool, str]]:
    raw_dir = project_root / "data" / "raw"
    truth_path = project_root / "data" / "metadata" / "synthetic_truth.json"
    truth: dict[str, Any] = json.loads(truth_path.read_text(encoding="utf-8"))
    frames = {
        file_name: pd.read_csv(raw_dir / file_name)
        for file_name in FILE_NAMES
    }
    appointments = frames["appointments.csv"]
    outlets = frames["outlets.csv"]
    stylists = frames["stylists.csv"]
    services = frames["services.csv"]
    product_sales = frames["product_sales.csv"]
    assignments = frames["experiment_assignments.csv"]
    historical = frames["historical_did.csv"]
    checks: list[tuple[str, bool, str]] = []

    def record(name: str, condition: bool, detail: str) -> None:
        checks.append((name, bool(condition), detail))

    for file_name, frame in frames.items():
        record(
            f"{file_name} columns",
            list(frame.columns) == EXPECTED_COLUMNS[file_name],
            f"{len(frame.columns)} columns",
        )
        record(
            f"{file_name} SYNTHETIC label",
            bool((frame["data_label"] == DATA_LABEL).all()),
            f"{int((frame['data_label'] != DATA_LABEL).sum())} non-synthetic labels",
        )
        record(
            f"{file_name} row count metadata",
            len(frame) == truth["row_counts"][file_name],
            f"{len(frame):,} rows",
        )

    record(
        "Appointment count",
        len(appointments) == APPOINTMENT_ROWS,
        f"{len(appointments):,} rows (expected {APPOINTMENT_ROWS:,})",
    )
    record("Outlet count", len(outlets) == 22, f"{len(outlets)} outlets")
    record(
        "Stylist count",
        len(stylists) == 176,
        f"{len(stylists)} stylists",
    )
    record(
        "Service count",
        len(services) == 176,
        f"{len(services)} outlet-service entries",
    )
    record(
        "Assignment count",
        len(assignments) == CLIENT_COUNT,
        f"{len(assignments):,} customer assignments",
    )
    record(
        "Historical DiD count",
        len(historical) == 22 * 36,
        f"{len(historical)} outlet-month rows",
    )

    record(
        "Unique outlet IDs",
        outlets["outlet_id"].is_unique,
        f"{outlets['outlet_id'].nunique()} unique IDs",
    )
    record(
        "Unique stylist IDs",
        stylists["stylist_id"].is_unique,
        f"{stylists['stylist_id'].nunique()} unique IDs",
    )
    record(
        "Unique service IDs",
        services["service_id"].is_unique,
        f"{services['service_id'].nunique()} unique IDs",
    )
    record(
        "Unique assignment IDs and clients",
        assignments["assignment_id"].is_unique
        and assignments["client_id"].is_unique,
        f"{assignments['client_id'].nunique()} assigned clients",
    )
    record(
        "Unique sale IDs",
        product_sales["sale_id"].is_unique,
        f"{product_sales['sale_id'].nunique()} sale lines",
    )

    exact_duplicates = int(appointments.duplicated().sum())
    duplicate_id_rows = int(appointments["appointment_id"].duplicated().sum())
    record(
        "Intentional duplicate appointments",
        exact_duplicates == DUPLICATE_ROWS and duplicate_id_rows == DUPLICATE_ROWS,
        f"{exact_duplicates} exact duplicate rows; {duplicate_id_rows} repeated appointment IDs",
    )

    invalid_outlet_mask = appointments["outlet_id"].str.startswith(
        "OUTLET-ERR-", na=False
    )
    valid_outlet_ids = set(outlets["outlet_id"])
    record(
        "Appointment outlet references",
        set(appointments.loc[~invalid_outlet_mask, "outlet_id"]).issubset(
            valid_outlet_ids
        )
        and int(invalid_outlet_mask.sum())
        == truth["data_quality_issues"]["invalid_outlet_id"]["count"],
        f"{int(invalid_outlet_mask.sum())} deliberately invalid outlet IDs",
    )
    record(
        "Stylist references",
        set(appointments["stylist_id"].dropna()).issubset(set(stylists["stylist_id"])),
        f"{int(appointments['stylist_id'].isna().sum())} missing stylist IDs",
    )
    record(
        "Service references",
        set(appointments["service_id"]).issubset(set(services["service_id"])),
        f"{appointments['service_id'].nunique()} referenced services",
    )
    record(
        "Product appointment references",
        set(product_sales["appointment_id"]).issubset(
            set(appointments["appointment_id"])
        ),
        f"{len(product_sales):,} product sales lines",
    )
    record(
        "Product-sales expected row count",
        len(product_sales) == 72_835,
        f"{len(product_sales):,} rows (expected 72,835)",
    )
    record(
        "Historical outlet references",
        set(historical["outlet_id"]).issubset(valid_outlet_ids),
        f"{historical['outlet_id'].nunique()} historical outlets",
    )

    assignment_groups = assignments.set_index("client_id")["assigned_group"]
    identified_client_ids = set(appointments["client_id"].dropna())
    record(
        "Assignment covers identified clients",
        identified_client_ids == set(assignments["client_id"]),
        f"{len(identified_client_ids):,} identified appointment clients",
    )
    expected_groups = appointments["client_id"].map(assignment_groups)
    consistency = (
        appointments["experiment_group"].fillna("__MISSING__").to_numpy()
        == expected_groups.fillna("__MISSING__").to_numpy()
    ).all()
    record(
        "Customer assignment consistency",
        bool(consistency),
        "Appointment group matches the customer's single assignment",
    )
    allocation = assignments["assigned_group"].value_counts()
    record(
        "50:50 customer allocation",
        allocation.get("control", 0) == CLIENT_COUNT // 2
        and allocation.get("treatment", 0) == CLIENT_COUNT // 2,
        f"control={allocation.get('control', 0):,}, treatment={allocation.get('treatment', 0):,}",
    )
    missing_client_mask = appointments["client_id"].isna()
    record(
        "Unidentified walk-ins not assigned",
        bool(
            (appointments.loc[missing_client_mask, "booking_type"] == "walk-in").all()
            and appointments.loc[missing_client_mask, "experiment_group"].isna().all()
        ),
        f"{int(missing_client_mask.sum()):,} walk-ins without client/group IDs",
    )
    missing_percentages = {
        "client_id": appointments["client_id"].isna().mean() * 100,
        "stylist_id": appointments["stylist_id"].isna().mean() * 100,
        "revenue": appointments["revenue"].isna().mean() * 100,
        "experiment_group": appointments["experiment_group"].isna().mean() * 100,
    }
    record(
        "Missing-value percentages",
        abs(missing_percentages["client_id"] - 8.3333333333) < 0.00001
        and abs(missing_percentages["stylist_id"] - 1.0) < 0.00001
        and abs(missing_percentages["revenue"] - 0.5) < 0.00001
        and abs(missing_percentages["experiment_group"] - 8.3333333333) < 0.00001,
        ", ".join(f"{column}={percent:.4f}%" for column, percent in missing_percentages.items()),
    )

    quality_counts = {
        "missing_client_id_walk_in": int(appointments["client_id"].isna().sum()),
        "misclassified_no_show_as_cancellation": len(
            truth["misclassified_no_show_appointment_ids"]
        ),
        "inconsistent_haircut_service_name_appointment_rows": int(
            (
                appointments.loc[
                    appointments["service_name"].isin(
                        ["Hair cut", "Haircut Service"]
                    ),
                    "service_name",
                ].notna()
            ).sum()
        ),
        "missing_stylist_id": int(appointments["stylist_id"].isna().sum()),
        "duplicate_appointment_records": exact_duplicates,
        "missing_revenue": int(appointments["revenue"].isna().sum()),
        "invalid_negative_revenue": int(
            (appointments["revenue"].notna() & (appointments["revenue"] < 0)).sum()
        ),
        "invalid_outlet_id": int(invalid_outlet_mask.sum()),
    }
    expected_quality = truth["data_quality_issues"]
    for issue_name, count in quality_counts.items():
        expected_count = expected_quality[issue_name]["count"]
        record(
            f"Data-quality issue: {issue_name}",
            count == expected_count,
            f"{count:,} ({count * 100 / len(appointments):.4f}%; expected {expected_count:,})",
        )
    record(
        "Misclassified no-shows remain cancellations",
        set(truth["misclassified_no_show_appointment_ids"]).issubset(
            set(
                appointments.loc[
                    appointments["appointment_status"] == "Cancelled",
                    "appointment_id",
                ]
            )
        ),
        f"{len(truth['misclassified_no_show_appointment_ids']):,} flagged synthetic cases",
    )
    record(
        "Service-name variation exists",
        {"Haircut", "Hair cut", "Haircut Service"}.issubset(
            set(services.loc[services["service_category"] == "Haircut", "service_name"])
        ),
        "Three haircut name variants present in the service catalog",
    )
    record(
        "Revenue validity",
        bool((appointments["revenue"].dropna() > 0).sum()
        + (appointments["revenue"].dropna() == 0).sum()
        + (appointments["revenue"].dropna() < 0).sum()
        == appointments["revenue"].notna().sum())
        and int((appointments["revenue"].dropna() < 0).sum())
        == expected_quality["invalid_negative_revenue"]["count"],
        f"{int(appointments['revenue'].isna().sum()):,} missing and "
        f"{int((appointments['revenue'].dropna() < 0).sum()):,} negative values",
    )
    record(
        "DiD pre/post and region coverage",
        historical["month"].nunique() == 36
        and historical["treatment_region"].nunique() == 2
        and historical["post_intervention"].value_counts().get(0, 0) == 22 * 24
        and historical["post_intervention"].value_counts().get(1, 0) == 22 * 12,
        "36 months: 24 pre-intervention, 12 post-intervention, two regions",
    )

    # Release the loaded tables before allocating the second deterministic copy.
    del frames, appointments, outlets, stylists, services, product_sales, assignments
    del historical
    with tempfile.TemporaryDirectory(prefix="salon-synthetic-repro-") as temp_dir:
        temp_root = Path(temp_dir)
        generate_data(temp_root, seed=SEED, verbose=False)
        files_to_compare = [
            *(f"data/raw/{name}" for name in FILE_NAMES),
            "data/metadata/synthetic_truth.json",
        ]
        reproducible = all(
            _sha256(project_root / relative_path)
            == _sha256(temp_root / relative_path)
            for relative_path in files_to_compare
        )
    record(
        "Fixed-seed reproducibility",
        reproducible,
        f"Compared SHA-256 for {len(files_to_compare)} generated files at seed {SEED}",
    )
    return checks


def main() -> None:
    checks = validate()
    for name, passed, detail in checks:
        print(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")
    failures = [name for name, passed, _ in checks if not passed]
    print(f"\n{len(checks) - len(failures)}/{len(checks)} validation checks passed.")
    if failures:
        raise SystemExit(f"Validation failed: {', '.join(failures)}")


if __name__ == "__main__":
    main()
