"""Generate reproducible, explicitly synthetic salon experiment datasets."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SEED = 20261115
APPOINTMENT_ROWS = 300_000
DUPLICATE_ROWS = 300
CLIENT_COUNT = 100_000
HISTORICAL_MONTHS = 36
DATA_LABEL = "SYNTHETIC"

SERVICE_CATEGORIES = [
    "Haircut",
    "Hair coloring",
    "Hair styling",
    "Spa treatment",
    "Manicure",
    "Facial",
    "Beard trim",
    "Bridal styling",
]
CANONICAL_SERVICE_NAMES = {
    "Haircut": "Haircut",
    "Hair coloring": "Hair coloring",
    "Hair styling": "Hair styling",
    "Spa treatment": "Spa treatment",
    "Manicure": "Manicure",
    "Facial": "Facial",
    "Beard trim": "Beard trim",
    "Bridal styling": "Bridal styling",
}
BASE_PRICES = np.array([450, 1600, 900, 2200, 700, 1200, 400, 4500])
FILE_NAMES = [
    "appointments.csv",
    "outlets.csv",
    "stylists.csv",
    "services.csv",
    "product_sales.csv",
    "experiment_assignments.csv",
    "historical_did.csv",
]


def _pick(rng: np.random.Generator, eligible: np.ndarray, count: int) -> np.ndarray:
    candidates = np.flatnonzero(eligible)
    if len(candidates) < count:
        raise ValueError(f"Only {len(candidates)} eligible rows for {count} requested.")
    return rng.choice(candidates, size=count, replace=False)


def _build_reference_tables(
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, np.ndarray, np.ndarray, np.ndarray]:
    outlet_count = 22
    outlet_ids = np.array([f"SYN-OUT-{i:03d}" for i in range(1, outlet_count + 1)])
    regions = np.array(["Treatment region"] * 11 + ["Comparison region"] * 11)
    rng.shuffle(regions)
    outlets = pd.DataFrame(
        {
            "outlet_id": outlet_ids,
            "outlet_name": [f"Coimbatore Synthetic Salon {i:02d}" for i in range(1, 23)],
            "region_group": regions,
            "data_label": DATA_LABEL,
        }
    )

    stylist_ids = np.empty((outlet_count, 8), dtype=object)
    stylist_rows: list[dict[str, str]] = []
    for outlet_index, outlet_id in enumerate(outlet_ids):
        for stylist_number in range(1, 9):
            stylist_id = f"SYN-STY-{outlet_index + 1:02d}-{stylist_number:02d}"
            stylist_ids[outlet_index, stylist_number - 1] = stylist_id
            stylist_rows.append(
                {
                    "stylist_id": stylist_id,
                    "outlet_id": outlet_id,
                    "experience_band": ["junior", "mid", "senior"][
                        (stylist_number + outlet_index) % 3
                    ],
                    "data_label": DATA_LABEL,
                }
            )
    stylists = pd.DataFrame(stylist_rows)

    service_ids = np.empty((outlet_count, len(SERVICE_CATEGORIES)), dtype=object)
    service_names = np.empty_like(service_ids)
    service_rows: list[dict[str, str]] = []
    for outlet_index, outlet_id in enumerate(outlet_ids):
        for service_index, category in enumerate(SERVICE_CATEGORIES):
            service_id = f"SYN-SRV-{outlet_index + 1:02d}-{service_index + 1:02d}"
            service_ids[outlet_index, service_index] = service_id
            service_name = CANONICAL_SERVICE_NAMES[category]
            if category == "Haircut":
                service_name = ["Haircut", "Hair cut", "Haircut Service"][
                    outlet_index % 3
                ]
            service_names[outlet_index, service_index] = service_name
            service_rows.append(
                {
                    "service_id": service_id,
                    "outlet_id": outlet_id,
                    "service_category": category,
                    "service_name": service_name,
                    "canonical_service_name": CANONICAL_SERVICE_NAMES[category],
                    "data_label": DATA_LABEL,
                }
            )
    services = pd.DataFrame(service_rows)
    return outlets, stylists, services, outlet_ids, stylist_ids, service_ids


def _build_historical_data(
    rng: np.random.Generator, outlets: pd.DataFrame
) -> pd.DataFrame:
    months = pd.date_range("2023-01-01", periods=HISTORICAL_MONTHS, freq="MS")
    rows: list[dict[str, Any]] = []
    outlet_effects = rng.normal(0, 0.008, size=len(outlets))
    for outlet_index, outlet in outlets.iterrows():
        treated = outlet["region_group"] == "Treatment region"
        for month_index, month in enumerate(months):
            post = month >= pd.Timestamp("2025-01-01")
            seasonality = 0.006 * np.sin(2 * np.pi * (month.month - 1) / 12)
            common_trend = 0.00015 * month_index
            differential_pretrend = 0.00045 * month_index if treated else 0.0
            intervention_effect = -0.02 if treated and post else 0.0
            simulated_rate = np.clip(
                0.105
                + seasonality
                + common_trend
                + differential_pretrend
                + outlet_effects[outlet_index]
                + intervention_effect,
                0.02,
                0.35,
            )
            appointment_count = int(rng.integers(350, 501))
            no_show_count = int(rng.binomial(appointment_count, simulated_rate))
            rows.append(
                {
                    "month": month.strftime("%Y-%m-%d"),
                    "outlet_id": outlet["outlet_id"],
                    "region_group": outlet["region_group"],
                    "treatment_region": int(treated),
                    "post_intervention": int(post),
                    "intervention_active": int(treated and post),
                    "appointment_count": appointment_count,
                    "no_show_count": no_show_count,
                    "no_show_rate": no_show_count / appointment_count,
                    "revenue_per_visit": round(
                        max(100.0, rng.normal(1180 + 25 * np.sin(month.month), 95)),
                        2,
                    ),
                    "data_label": DATA_LABEL,
                }
            )
    return pd.DataFrame(rows)


def generate_frames(seed: int = SEED) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Build every synthetic table deterministically from the supplied seed."""
    rng = np.random.default_rng(seed)
    base_rows = APPOINTMENT_ROWS - DUPLICATE_ROWS
    outlets, stylists, services, outlet_ids, stylist_ids, service_ids = (
        _build_reference_tables(rng)
    )

    client_ids = np.array([f"SYN-CLIENT-{i:06d}" for i in range(1, CLIENT_COUNT + 1)])
    client_treatment = np.zeros(CLIENT_COUNT, dtype=bool)
    randomized_clients = rng.permutation(CLIENT_COUNT)
    client_treatment[randomized_clients[: CLIENT_COUNT // 2]] = True

    additional_visits = base_rows - CLIENT_COUNT
    visit_weights = np.where(client_treatment, 1.04, 1.0)
    visit_counts = 1 + rng.multinomial(
        additional_visits, visit_weights / visit_weights.sum()
    )
    client_index = np.repeat(np.arange(CLIENT_COUNT), visit_counts)
    visit_number = np.arange(base_rows) - np.repeat(
        np.cumsum(visit_counts) - visit_counts, visit_counts
    )
    row_order = rng.permutation(base_rows)
    client_index = client_index[row_order]
    visit_number = visit_number[row_order]

    outlet_index = rng.integers(0, len(outlet_ids), size=base_rows)
    service_index = rng.integers(0, len(SERVICE_CATEGORIES), size=base_rows)
    appointment_date = pd.Timestamp("2025-01-01") + pd.to_timedelta(
        rng.integers(0, 365, size=base_rows), unit="D"
    )
    booking_type = rng.choice(
        ["online", "phone", "walk-in"], size=base_rows, p=[0.60, 0.25, 0.15]
    )
    booking_lead = rng.integers(1, 46, size=base_rows)
    booking_date = appointment_date - pd.to_timedelta(booking_lead, unit="D")
    booking_date = booking_date.where(booking_type != "walk-in", appointment_date)

    treatment_for_visit = client_treatment[client_index]
    no_show_probability = np.where(treatment_for_visit, 0.095, 0.12)
    cancellation_probability = np.where(treatment_for_visit, 0.083, 0.08)
    outcome_draw = rng.random(base_rows)
    true_no_show = outcome_draw < no_show_probability
    true_cancel = (outcome_draw >= no_show_probability) & (
        outcome_draw < no_show_probability + cancellation_probability
    )
    appointment_status = np.full(base_rows, "Completed", dtype=object)
    appointment_status[true_no_show] = "No-show"
    appointment_status[true_cancel] = "Cancelled"

    service_prices = BASE_PRICES[service_index]
    treatment_revenue_multiplier = np.where(treatment_for_visit, 1.02, 1.0)
    discount_rate = rng.uniform(0, 0.15, size=base_rows)
    discount = np.round(service_prices * rng.uniform(0.85, 1.15, size=base_rows) * discount_rate, 2)
    revenue = np.round(
        service_prices
        * rng.uniform(0.85, 1.15, size=base_rows)
        * treatment_revenue_multiplier
        - discount,
        2,
    )
    revenue = np.maximum(revenue, 50)
    revenue[appointment_status != "Completed"] = 0
    complaint_probability = np.where(treatment_for_visit, 0.017, 0.015)

    appointment_frame = pd.DataFrame(
        {
            "appointment_id": [f"SYN-APT-{i:09d}" for i in range(1, base_rows + 1)],
            "client_id": client_ids[client_index],
            "outlet_id": outlet_ids[outlet_index],
            "stylist_id": stylist_ids[
                outlet_index, rng.integers(0, stylist_ids.shape[1], size=base_rows)
            ],
            "service_id": service_ids[outlet_index, service_index],
            "service_name": np.asarray(services["service_name"]).reshape(
                len(outlet_ids), len(SERVICE_CATEGORIES)
            )[outlet_index, service_index],
            "booking_date": booking_date,
            "appointment_date": appointment_date,
            "booking_type": booking_type,
            "appointment_status": appointment_status,
            "revenue": revenue,
            "discount": discount,
            "experiment_group": np.where(treatment_for_visit, "treatment", "control"),
            "is_repeat_visit": (visit_number > 0).astype(int),
            "customer_complaint_or_opt_out": (
                rng.random(base_rows) < complaint_probability
            ).astype(int),
            "data_label": DATA_LABEL,
        }
    )

    misclassified_indices = _pick(rng, true_no_show, 1_200)
    appointment_frame.loc[misclassified_indices, "appointment_status"] = "Cancelled"

    walk_in_candidates = np.flatnonzero(booking_type == "walk-in")
    rng.shuffle(walk_in_candidates)
    remaining_visits = visit_counts.copy()
    missing_client_indices: list[int] = []
    for row_index in walk_in_candidates:
        client = client_index[row_index]
        if remaining_visits[client] > 1:
            missing_client_indices.append(int(row_index))
            remaining_visits[client] -= 1
            if len(missing_client_indices) == 25_000:
                break
    if len(missing_client_indices) != 25_000:
        raise ValueError("Could not create the requested missing walk-in client IDs.")
    appointment_frame.loc[missing_client_indices, "client_id"] = np.nan
    appointment_frame.loc[missing_client_indices, "experiment_group"] = np.nan

    stylist_missing_indices = _pick(rng, np.ones(base_rows, dtype=bool), 3_000)
    revenue_missing_indices = _pick(rng, np.ones(base_rows, dtype=bool), 1_500)
    remaining_for_invalid_revenue = np.ones(base_rows, dtype=bool)
    remaining_for_invalid_revenue[revenue_missing_indices] = False
    revenue_invalid_indices = _pick(
        rng,
        remaining_for_invalid_revenue & (appointment_frame["revenue"].to_numpy() > 0),
        300,
    )
    outlet_invalid_indices = _pick(rng, np.ones(base_rows, dtype=bool), 300)
    appointment_frame.loc[stylist_missing_indices, "stylist_id"] = np.nan
    appointment_frame.loc[revenue_missing_indices, "revenue"] = np.nan
    appointment_frame.loc[revenue_invalid_indices, "revenue"] = -np.abs(
        appointment_frame.loc[revenue_invalid_indices, "revenue"].to_numpy()
    )
    appointment_frame.loc[outlet_invalid_indices, "outlet_id"] = [
        f"OUTLET-ERR-{i:04d}" for i in range(1, len(outlet_invalid_indices) + 1)
    ]

    issue_indices = set(misclassified_indices.tolist())
    issue_indices.update(missing_client_indices)
    issue_indices.update(stylist_missing_indices.tolist())
    issue_indices.update(revenue_missing_indices.tolist())
    issue_indices.update(revenue_invalid_indices.tolist())
    issue_indices.update(outlet_invalid_indices.tolist())
    duplicate_source_mask = np.ones(base_rows, dtype=bool)
    if issue_indices:
        duplicate_source_mask[np.fromiter(issue_indices, dtype=int)] = False
    duplicate_source_indices = _pick(rng, duplicate_source_mask, DUPLICATE_ROWS)
    duplicate_rows = appointment_frame.iloc[duplicate_source_indices].copy()
    appointment_frame = pd.concat(
        [appointment_frame, duplicate_rows], ignore_index=True
    )

    assignments = pd.DataFrame(
        {
            "assignment_id": [
                f"SYN-EXP-{i:06d}" for i in range(1, CLIENT_COUNT + 1)
            ],
            "client_id": client_ids,
            "experiment_name": "Smart Appointment Reminder System",
            "assigned_group": np.where(client_treatment, "treatment", "control"),
            "randomization_unit": "identified customer",
            "assignment_probability": 0.5,
            "assignment_date": "2024-12-01",
            "data_label": DATA_LABEL,
        }
    )

    valid_appointment_ids = appointment_frame.loc[
        (appointment_frame["appointment_status"] == "Completed")
        & appointment_frame["revenue"].notna()
        & (appointment_frame["revenue"] > 0),
        "appointment_id",
    ].drop_duplicates()
    sale_appointment_ids = valid_appointment_ids[
        rng.random(len(valid_appointment_ids)) < 0.28
    ].to_numpy()
    sale_rows: list[dict[str, Any]] = []
    for sale_number, appointment_id in enumerate(sale_appointment_ids, start=1):
        # Product sales use the appointment's original outlet assignment, not an
        # independently corrupted outlet value from the appointment table.
        original_row = int(appointment_id.rsplit("-", 1)[1]) - 1
        outlet_id = outlet_ids[outlet_index[original_row]]
        line_count = 2 if rng.random() < 0.08 else 1
        for line_number in range(1, line_count + 1):
            quantity = int(rng.integers(1, 4))
            unit_price = float(rng.choice([180, 250, 320, 450, 650, 900]))
            sale_rows.append(
                {
                    "sale_id": f"SYN-SALE-{sale_number:07d}-{line_number}",
                    "product_id": f"SYN-PROD-{int(rng.integers(1, 25)):03d}",
                    "appointment_id": appointment_id,
                    "outlet_id": outlet_id,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "sales_amount": round(quantity * unit_price, 2),
                    "data_label": DATA_LABEL,
                }
            )
    product_sales = pd.DataFrame(
        sale_rows,
        columns=[
            "sale_id",
            "product_id",
            "appointment_id",
            "outlet_id",
            "quantity",
            "unit_price",
            "sales_amount",
            "data_label",
        ],
    )

    historical = _build_historical_data(rng, outlets)
    frames = {
        "appointments.csv": appointment_frame,
        "outlets.csv": outlets,
        "stylists.csv": stylists,
        "services.csv": services,
        "product_sales.csv": product_sales,
        "experiment_assignments.csv": assignments,
        "historical_did.csv": historical,
    }

    haircut_service_ids = set(
        services.loc[services["service_category"] == "Haircut", "service_id"]
    )
    appointment_haircut_names = appointment_frame.loc[
        appointment_frame["service_id"].isin(haircut_service_ids), "service_name"
    ]
    inconsistent_haircut_rows = int((appointment_haircut_names != "Haircut").sum())
    quality_counts = {
        "missing_client_id_walk_in": int(appointment_frame["client_id"].isna().sum()),
        "misclassified_no_show_as_cancellation": len(misclassified_indices),
        "inconsistent_haircut_service_name_appointment_rows": inconsistent_haircut_rows,
        "missing_stylist_id": int(appointment_frame["stylist_id"].isna().sum()),
        "duplicate_appointment_records": int(appointment_frame.duplicated().sum()),
        "missing_revenue": int(appointment_frame["revenue"].isna().sum()),
        "invalid_negative_revenue": int(
            (appointment_frame["revenue"].notna() & (appointment_frame["revenue"] < 0)).sum()
        ),
        "invalid_outlet_id": int(
            appointment_frame["outlet_id"].str.startswith("OUTLET-ERR-").sum()
        ),
    }
    quality_issues = {
        key: {
            "count": count,
            "percent_of_appointments": round(
                count * 100 / len(appointment_frame), 6
            ),
        }
        for key, count in quality_counts.items()
    }

    truth = {
        "data_label": DATA_LABEL,
        "description": (
            "Ground-truth generation parameters for synthetic development data. "
            "Never use this file to calculate or report experiment estimates."
        ),
        "random_seed": seed,
        "row_counts": {name: int(len(frame)) for name, frame in frames.items()},
        "data_quality_issues": quality_issues,
        "misclassified_no_show_appointment_ids": sorted(
            appointment_frame.loc[
                appointment_frame["appointment_id"].isin(
                    [f"SYN-APT-{i + 1:09d}" for i in misclassified_indices]
                ),
                "appointment_id",
            ].unique()
        ),
        "ab_experiment": {
            "experiment_name": "Smart Appointment Reminder System",
            "control": "Normal appointment process",
            "treatment": "WhatsApp appointment reminder with rescheduling option",
            "randomization_unit": "identified customer",
            "allocation": {"control": 0.5, "treatment": 0.5},
            "primary_metric": "No-show rate",
            "secondary_metrics": [
                "Customer retention (repeat visit within generated appointment period)",
                "Revenue per visit",
            ],
            "guardrails": [
                "Cancellation rate",
                "Discount cost",
                "Customer complaints/opt-outs",
            ],
            "true_simulated_effects": {
                "no_show_probability_control": 0.12,
                "no_show_probability_treatment": 0.095,
                "no_show_absolute_effect_percentage_points": -2.5,
                "cancellation_probability_control": 0.08,
                "cancellation_probability_treatment": 0.083,
                "additional_visit_allocation_weight_control": 1.0,
                "additional_visit_allocation_weight_treatment": 1.04,
                "revenue_multiplier_control": 1.0,
                "revenue_multiplier_treatment": 1.02,
                "complaint_or_opt_out_probability_control": 0.015,
                "complaint_or_opt_out_probability_treatment": 0.017,
            },
            "interpretation": (
                "These are programmed synthetic mechanisms, not measured outcomes "
                "or claims about real salons."
            ),
        },
        "historical_did_simulation": {
            "separate_from_ab_experiment": True,
            "observation_unit": "outlet-month",
            "periods": HISTORICAL_MONTHS,
            "pre_intervention_months": 24,
            "post_intervention_months": 12,
            "intervention_month": "2025-01",
            "treated_outlets": 11,
            "comparison_outlets": 11,
            "outcome": "monthly no-show rate",
            "assumptions": {
                "initial_base_no_show_rate": 0.105,
                "common_monthly_trend": 0.00015,
                "comparison_pretrend_per_month": 0.00015,
                "treated_pretrend_per_month": 0.00060,
                "intervention_effect_on_treated_no_show_probability": -0.02,
                "seasonality": "common sinusoidal month-of-year component",
                "outlet_effects": "random normal outlet-level shifts",
                "sampling": "monthly binomial no-show counts",
            },
            "parallel_trends_note": (
                "A differential pre-intervention trend is deliberately included; "
                "parallel trends are not guaranteed and may be rejected."
            ),
        },
        "limitations": [
            "All entities, outcomes, and mechanisms are fictional and synthetic.",
            "No real names, phone numbers, or personal information are present.",
            "The treatment assignment is synthetic and is not an implemented service.",
            "The historical simulation is distinct from the randomized A/B data.",
            "No cleaning or correction of the injected data-quality issues is done.",
        ],
    }
    return frames, truth


def generate_data(
    project_root: Path = PROJECT_ROOT, seed: int = SEED, verbose: bool = True
) -> dict[str, int]:
    """Overwrite the named synthetic outputs; never append to existing files."""
    frames, truth = generate_frames(seed)
    raw_dir = project_root / "data" / "raw"
    metadata_dir = project_root / "data" / "metadata"
    raw_dir.mkdir(parents=True, exist_ok=True)
    metadata_dir.mkdir(parents=True, exist_ok=True)

    for file_name, frame in frames.items():
        frame.to_csv(raw_dir / file_name, index=False, float_format="%.6f")
    truth_path = metadata_dir / "synthetic_truth.json"
    truth_path.write_text(
        json.dumps(truth, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    row_counts = {name: int(len(frame)) for name, frame in frames.items()}
    if verbose:
        for name, count in row_counts.items():
            print(f"{name}: {count:,} rows")
        print(f"Truth metadata: {truth_path}")
    return row_counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the project's reproducible synthetic salon datasets."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=SEED,
        help=f"Random seed (default: {SEED}).",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=PROJECT_ROOT,
        help="Project root in which data/raw and data/metadata are written.",
    )
    args = parser.parse_args()
    generate_data(args.project_root.resolve(), args.seed)


if __name__ == "__main__":
    main()
