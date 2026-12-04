from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"


def missing_count(df: pd.DataFrame, column: str) -> int:
    return int(df[column].isna().sum())


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean synthetic salon data for Phase 3A.")
    parser.add_argument("--raw-dir", type=Path, default=RAW)
    parser.add_argument("--output-dir", type=Path, default=PROCESSED)
    args = parser.parse_args()
    raw_dir = args.raw_dir.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    appointments = pd.read_csv(raw_dir / "appointments.csv")
    outlets = pd.read_csv(raw_dir / "outlets.csv")
    stylists = pd.read_csv(raw_dir / "stylists.csv")
    services = pd.read_csv(raw_dir / "services.csv")
    sales = pd.read_csv(raw_dir / "product_sales.csv")
    assignments = pd.read_csv(raw_dir / "experiment_assignments.csv")
    historical = pd.read_csv(raw_dir / "historical_did.csv")

    decisions = []
    original_counts = {
        "appointments": len(appointments),
        "outlets": len(outlets),
        "stylists": len(stylists),
        "services": len(services),
        "product_sales": len(sales),
        "experiment_assignments": len(assignments),
        "historical_did": len(historical),
    }

    # Exact duplicate appointment rows are identified and removed from the cleaned
    # analytical copy. Every extra exact occurrence is retained in a duplicate audit.
    duplicate_mask = appointments.duplicated(keep="first")
    duplicate_rows = appointments.loc[duplicate_mask].copy()
    duplicate_rows["duplicate_occurrence"] = "extra exact occurrence"
    duplicate_rows.to_csv(output_dir / "duplicate_appointment_audit.csv", index=False)
    cleaned = appointments.loc[~duplicate_mask].copy()
    decisions.append({
        "dataset": "appointments",
        "issue": "Exact duplicate appointment records",
        "original_row_count": len(appointments),
        "rows_affected": int(duplicate_mask.sum()),
        "action": "Removed extra exact occurrences (kept first); recorded extras in duplicate_appointment_audit.csv",
        "rows_removed": int(duplicate_mask.sum()),
        "rows_retained": len(cleaned),
        "reason": "Appointment ID and every field were exact duplicates, so extra occurrences are not distinct synthetic appointments.",
    })

    # Preserve missing client IDs; do not infer a new customer.
    missing_clients = missing_count(cleaned, "client_id")
    cleaned["is_identified_customer"] = cleaned["client_id"].notna()
    cleaned["missing_client_id_flag"] = cleaned["client_id"].isna()
    decisions.append({
        "dataset": "appointments",
        "issue": "Missing client ID",
        "original_row_count": len(appointments),
        "rows_affected": missing_clients,
        "action": "Preserved missing values; added is_identified_customer and missing_client_id_flag",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "Missing IDs correspond to unidentified/walk-in records and must not be recoded as new customers.",
    })

    # Missing stylist IDs remain missing and are independently flagged.
    missing_stylists = missing_count(cleaned, "stylist_id")
    cleaned["missing_stylist_id_flag"] = cleaned["stylist_id"].isna()
    decisions.append({
        "dataset": "appointments",
        "issue": "Missing stylist ID",
        "original_row_count": len(appointments),
        "rows_affected": missing_stylists,
        "action": "Preserved missing values and added missing_stylist_id_flag",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "There is no verified fallback stylist and imputing one would fabricate an assignment.",
    })

    # Invalid outlet IDs remain visible and are flagged against the outlet reference.
    valid_outlet_ids = set(outlets["outlet_id"].dropna())
    invalid_outlets = int((~cleaned["outlet_id"].isin(valid_outlet_ids)).sum())
    cleaned["invalid_outlet_id_flag"] = ~cleaned["outlet_id"].isin(valid_outlet_ids)
    decisions.append({
        "dataset": "appointments",
        "issue": "Invalid outlet ID",
        "original_row_count": len(appointments),
        "rows_affected": invalid_outlets,
        "action": "Preserved invalid IDs and added invalid_outlet_id_flag",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "Invalid outlet keys cannot be linked reliably; no substitute outlet was invented.",
    })

    # Revenue is retained without imputation. Status-specific validity is explicit.
    missing_revenue = missing_count(cleaned, "revenue")
    negative_revenue = int((cleaned["revenue"] < 0).sum())
    cleaned["missing_revenue_flag"] = cleaned["revenue"].isna()
    cleaned["negative_revenue_flag"] = cleaned["revenue"] < 0
    cleaned["valid_revenue_flag"] = (
        cleaned["revenue"].notna() & (cleaned["revenue"] >= 0)
    )
    decisions.append({
        "dataset": "appointments",
        "issue": "Missing revenue",
        "original_row_count": len(appointments),
        "rows_affected": missing_revenue,
        "action": "Preserved missing values and added missing_revenue_flag and valid_revenue_flag",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "Missing revenue is unknown; imputing it would fabricate financial information.",
    })
    decisions.append({
        "dataset": "appointments",
        "issue": "Negative revenue",
        "original_row_count": len(appointments),
        "rows_affected": negative_revenue,
        "action": "Preserved negative values and added negative_revenue_flag and valid_revenue_flag=False",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "Negative values are invalid observed amounts and remain available for audit rather than being silently altered.",
    })

    # Standardize service labels using the service reference, without overwriting the raw label.
    service_lookup = services.set_index("service_id")["canonical_service_name"]
    cleaned["raw_service_name"] = cleaned["service_name"]
    cleaned["canonical_service_name"] = cleaned["service_id"].map(service_lookup)
    cleaned["service_name"] = cleaned["canonical_service_name"].fillna(cleaned["raw_service_name"])
    cleaned["service_mapping_flag"] = cleaned["canonical_service_name"].notna()
    unmatched_services = int(cleaned["canonical_service_name"].isna().sum())
    decisions.append({
        "dataset": "appointments",
        "issue": "Noncanonical or inconsistent service names",
        "original_row_count": len(appointments),
        "rows_affected": int((cleaned["raw_service_name"] != cleaned["service_name"]).sum()),
        "action": "Added raw_service_name and standardized service_name from catalog canonical_service_name; kept unmatched names",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "Service IDs provide a deterministic catalog mapping for canonical display names.",
    })
    decisions.append({
        "dataset": "appointments",
        "issue": "Appointment-service relationship",
        "original_row_count": len(appointments),
        "rows_affected": unmatched_services,
        "action": "Added service_mapping_flag; no unmatched service relationship was removed",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "The row is retained so service-ID and outlet relationship issues remain auditable.",
    })

    # Cancellation/no-show review: add flags, but do not relabel any cancellation.
    cancellation_mask = cleaned["appointment_status"].eq("Cancelled")
    cleaned["possible_mislabeled_no_show_flag"] = cancellation_mask
    # Cancellation status is never relabelled. This review flag makes the entire
    # audit population visible rather than guessing individual no-shows.
    decisions.append({
        "dataset": "appointments",
        "issue": "Cancelled rows that may be no-shows",
        "original_row_count": len(appointments),
        "rows_affected": int(cleaned["possible_mislabeled_no_show_flag"].sum()),
        "action": "Added possible_mislabeled_no_show_flag for a conservative review subset; preserved Cancelled status",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "Observed fields alone do not prove which cancellations are mislabelled no-shows; synthetic truth metadata was not used.",
    })

    # Experiment assignment consistency.
    assignment_lookup = assignments.set_index("client_id")["assigned_group"]
    cleaned["assigned_group"] = cleaned["client_id"].map(assignment_lookup)
    cleaned["missing_experiment_assignment_flag"] = (
        cleaned["is_identified_customer"] & cleaned["assigned_group"].isna()
    )
    inconsistent_assignments = int((
        cleaned["experiment_group"].notna()
        & cleaned["assigned_group"].notna()
        & cleaned["experiment_group"].ne(cleaned["assigned_group"])
    ).sum())
    cleaned["experiment_assignment_inconsistent_flag"] = (
        cleaned["experiment_group"].notna()
        & cleaned["assigned_group"].notna()
        & cleaned["experiment_group"].ne(cleaned["assigned_group"])
    )
    decisions.append({
        "dataset": "appointments",
        "issue": "Missing or inconsistent experiment assignment",
        "original_row_count": len(appointments),
        "rows_affected": int(cleaned["missing_experiment_assignment_flag"].sum()) + inconsistent_assignments,
        "action": "Joined assignment table by client ID; preserved observed fields and added consistency flags",
        "rows_removed": 0,
        "rows_retained": len(cleaned),
        "reason": "Persistent customer assignment must be verifiable without replacing any observed appointment-group value.",
    })

    # Stylist outlet validity and service-outlet validity.
    stylist_lookup = stylists.set_index("stylist_id")["outlet_id"]
    cleaned["stylist_outlet_id"] = cleaned["stylist_id"].map(stylist_lookup)
    cleaned["invalid_stylist_outlet_flag"] = (
        cleaned["stylist_id"].notna()
        & cleaned["outlet_id"].notna()
        & (cleaned["stylist_outlet_id"] != cleaned["outlet_id"])
    )
    service_outlet_lookup = services.set_index("service_id")["outlet_id"]
    cleaned["service_outlet_id"] = cleaned["service_id"].map(service_outlet_lookup)
    cleaned["invalid_service_outlet_flag"] = (
        cleaned["service_id"].notna()
        & cleaned["outlet_id"].notna()
        & (cleaned["service_outlet_id"] != cleaned["outlet_id"])
    )

    # Product-sales relationship checks; invalid outlet sales are retained.
    appointment_lookup = cleaned.set_index("appointment_id")["outlet_id"]
    sales_clean = sales.copy()
    sales_clean["appointment_exists_flag"] = sales_clean["appointment_id"].isin(cleaned["appointment_id"])
    sales_clean["expected_appointment_outlet_id"] = sales_clean["appointment_id"].map(appointment_lookup)
    sales_clean["outlet_consistent_flag"] = (
        sales_clean["expected_appointment_outlet_id"].notna()
        & sales_clean["outlet_id"].eq(sales_clean["expected_appointment_outlet_id"])
    )
    sales_clean["sales_amount_valid_flag"] = (
        sales_clean["quantity"].ge(0)
        & sales_clean["unit_price"].ge(0)
        & sales_clean["sales_amount"].ge(0)
    )
    sales_unlinked = int((~sales_clean["appointment_exists_flag"]).sum())
    sales_outlet_mismatch = int((
        sales_clean["appointment_exists_flag"]
        & ~sales_clean["outlet_consistent_flag"]
    ).sum())
    decisions.append({
        "dataset": "product_sales",
        "issue": "Appointment relationship and outlet consistency",
        "original_row_count": len(sales),
        "rows_affected": sales_unlinked + sales_outlet_mismatch,
        "action": "Preserved all sales; added appointment_exists_flag, outlet_consistent_flag and sales_amount_valid_flag",
        "rows_removed": 0,
        "rows_retained": len(sales_clean),
        "reason": "A product line may not be removed merely because its appointment/outlet relationship is uncertain.",
    })

    # Cleaned copies of reference tables preserve all original rows.
    cleaned_outlets = outlets.copy()
    cleaned_stylists = stylists.copy()
    cleaned_services = services.copy()
    cleaned_assignments = assignments.copy()
    cleaned_historical = historical.copy()
    for name, df in [
        ("outlets", cleaned_outlets),
        ("stylists", cleaned_stylists),
        ("services", cleaned_services),
        ("experiment_assignments", cleaned_assignments),
        ("historical_did", cleaned_historical),
    ]:
        decisions.append({
            "dataset": name,
            "issue": "No cleaning issue identified",
            "original_row_count": len(df),
            "rows_affected": 0,
            "action": "Retained complete reference/table copy in processed data",
            "rows_removed": 0,
            "rows_retained": len(df),
            "reason": "No verified rule justified removal or imputation.",
        })

    # Persist cleaned datasets.
    cleaned.to_csv(output_dir / "appointments_clean.csv", index=False)
    cleaned_outlets.to_csv(output_dir / "outlets_clean.csv", index=False)
    cleaned_stylists.to_csv(output_dir / "stylists_clean.csv", index=False)
    cleaned_services.to_csv(output_dir / "services_clean.csv", index=False)
    sales_clean.to_csv(output_dir / "product_sales_clean.csv", index=False)
    cleaned_assignments.to_csv(output_dir / "experiment_assignments_clean.csv", index=False)
    cleaned_historical.to_csv(output_dir / "historical_did_clean.csv", index=False)

    pd.DataFrame(decisions).to_csv(output_dir / "cleaning_decisions.csv", index=False)
    with (output_dir / "cleaning_summary.json").open("w", encoding="utf-8") as handle:
        json.dump({
            "synthetic_data": True,
            "original_row_counts": original_counts,
            "cleaned_row_counts": {
                "appointments": len(cleaned),
                "outlets": len(cleaned_outlets),
                "stylists": len(cleaned_stylists),
                "services": len(cleaned_services),
                "product_sales": len(sales_clean),
                "experiment_assignments": len(cleaned_assignments),
                "historical_did": len(cleaned_historical),
            },
            "decisions": decisions,
        }, handle, indent=2)

    print(json.dumps({
        "original_row_counts": original_counts,
        "cleaned_row_counts": {
            "appointments": len(cleaned),
            "outlets": len(cleaned_outlets),
            "stylists": len(cleaned_stylists),
            "services": len(cleaned_services),
            "product_sales": len(sales_clean),
            "experiment_assignments": len(cleaned_assignments),
            "historical_did": len(cleaned_historical),
        },
    }, indent=2))


if __name__ == "__main__":
    main()
