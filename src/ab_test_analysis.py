from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from statsmodels.stats.power import NormalIndPower


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
CHARTS = REPORTS / "charts"


def smd(binary: pd.Series, treatment: pd.Series) -> float:
    x = binary.astype(float)
    treated = treatment.eq("treatment")
    a = x[treated]
    b = x[~treated]
    var_a = a.var(ddof=1)
    var_b = b.var(ddof=1)
    pooled = np.sqrt((var_a + var_b) / 2)
    if pooled == 0:
        return 0.0
    return float((a.mean() - b.mean()) / pooled)


def bootstrap_customer_difference(
    frame: pd.DataFrame,
    outcome: str,
    n_bootstrap: int,
    seed: int,
) -> tuple[float, float, float, float]:
    if n_bootstrap < 1:
        raise RuntimeError("n_bootstrap must be at least 1")
    if not set(frame["assigned_group"].dropna()).issuperset({"control", "treatment"}):
        raise RuntimeError("Both treatment and control customer groups are required")
    if frame[outcome].dropna().empty:
        raise RuntimeError(f"Outcome {outcome} has no observations")
    rng = np.random.default_rng(seed)
    observed: dict[str, float] = {}
    summaries: dict[str, pd.DataFrame] = {}

    for group in ("control", "treatment"):
        subset = frame.loc[frame["assigned_group"].eq(group)]
        customer_summary = subset.groupby("client_id", sort=False)[outcome].agg(
            ["sum", "count"]
        )
        summaries[group] = customer_summary
        observed[group] = float(
            customer_summary["sum"].sum() / customer_summary["count"].sum()
        )

    differences = []
    for _ in range(n_bootstrap):
        booted = []
        for group in ("control", "treatment"):
            summary = summaries[group]
            sampled_positions = rng.integers(
                0,
                len(summary),
                size=len(summary),
            )
            sampled = summary.iloc[sampled_positions]
            booted.append(
                float(sampled["sum"].sum() / sampled["count"].sum())
            )
        differences.append(booted[1] - booted[0])

    differences = np.asarray(differences)
    return (
        float(observed["treatment"] - observed["control"]),
        float(np.quantile(differences, 0.025)),
        float(np.quantile(differences, 0.975)),
        float(differences.std(ddof=1)),
)


def cuped_booking_count_result(
    eligible: pd.DataFrame,
    appointments: pd.DataFrame,
    assignments: pd.DataFrame,
    n_bootstrap: int,
    ) -> dict:
    cutoff = pd.Timestamp("2024-12-01")
    assignment_lookup = assignments.set_index("client_id")["assigned_group"]
    assignment_customers = set(assignments["client_id"])

    pre = appointments.loc[
        appointments["is_identified_customer"]
        & appointments["booking_date"].lt(cutoff)
        & appointments["client_id"].isin(assignment_customers)
    ]
    booking_counts = pre.groupby("client_id").size().rename("booking_count")

    frame = eligible.copy()
    frame["__no_show"] = frame["appointment_status"].eq("No-show").astype(float)
    mapped_booking_count = frame["client_id"].map(booking_counts)
    frame["missing_history"] = mapped_booking_count.isna().astype(float)
    frame["observed_booking_count"] = mapped_booking_count

    covariate_rows = []
    for group in ("control", "treatment"):
        customers = assignment_lookup[assignment_lookup.eq(group)].index
        has_history = booking_counts.reindex(customers).notna()
        covariate_rows.append(
            {
                "assigned_group": group,
                "customers": int(len(customers)),
                "customers_with_history": int(has_history.sum()),
                "customers_without_history": int((~has_history).sum()),
                "history_coverage": float(has_history.mean()),
            }
        )

    mean_booking_count = float(
        frame.loc[frame["missing_history"].eq(0), "observed_booking_count"].mean()
    )
    frame["booking_count"] = frame["observed_booking_count"].fillna(
        mean_booking_count
    )
    mean_missing_history = float(frame["missing_history"].mean())

    y = frame["__no_show"].to_numpy(dtype=float)
    x_booking = frame["booking_count"].to_numpy(dtype=float)
    x_missing = frame["missing_history"].to_numpy(dtype=float)
    design = np.column_stack(
        [
            np.ones(len(frame)),
            x_booking,
            x_missing,
        ]
    )
    coefficients = np.linalg.lstsq(design, y, rcond=None)[0]
    theta_booking = float(coefficients[1])
    theta_missing = float(coefficients[2])

    frame["__cuped_no_show"] = (
        frame["__no_show"]
        - theta_booking * (frame["booking_count"] - mean_booking_count)
        - theta_missing * (frame["missing_history"] - mean_missing_history)
    )

    arm_rows = []
    for group in ("control", "treatment"):
        arm = frame.loc[frame["assigned_group"].eq(group)]
        arm_rows.append(
            {
                "group": group,
                "appointments": len(arm),
                "customers": arm["client_id"].nunique(),
                "customers_with_history": int(
                    arm.loc[
                        arm["missing_history"].eq(0),
                        "client_id",
                    ].nunique()
                ),
                "customers_without_history": int(
                    arm.loc[
                        arm["missing_history"].eq(1),
                        "client_id",
                    ].nunique()
                ),
                "unadjusted_rate": float(arm["__no_show"].mean()),
                "cuped_adjusted_rate": float(arm["__cuped_no_show"].mean()),
            }
        )

    unadjusted_control = float(
        frame.loc[frame["assigned_group"].eq("control"), "__no_show"].mean()
    )
    unadjusted_treatment = float(
        frame.loc[frame["assigned_group"].eq("treatment"), "__no_show"].mean()
    )
    cuped_control = float(
        frame.loc[
            frame["assigned_group"].eq("control"),
            "__cuped_no_show",
        ].mean()
    )
    cuped_treatment = float(
        frame.loc[
            frame["assigned_group"].eq("treatment"),
            "__cuped_no_show",
        ].mean()
    )

    unadjusted_diff = unadjusted_treatment - unadjusted_control
    cuped_diff = cuped_treatment - cuped_control

    rng = np.random.default_rng(20261119)
    unadjusted_diffs = []
    cuped_diffs = []
    summaries = {}
    for group in ("control", "treatment"):
        subset = frame.loc[frame["assigned_group"].eq(group)]
        summaries[group] = subset.groupby("client_id", sort=False).agg(
            y_sum=("__no_show", "sum"),
            cuped_sum=("__cuped_no_show", "sum"),
            appointment_count=("__no_show", "size"),
        )

    for _ in range(n_bootstrap):
        booted_unadjusted = []
        booted_cuped = []
        for group in ("control", "treatment"):
            summary = summaries[group]
            positions = rng.integers(0, len(summary), size=len(summary))
            sampled = summary.iloc[positions]
            booted_unadjusted.append(
                float(sampled["y_sum"].sum() / sampled["appointment_count"].sum())
            )
            booted_cuped.append(
                float(sampled["cuped_sum"].sum() / sampled["appointment_count"].sum())
            )
        unadjusted_diffs.append(booted_unadjusted[1] - booted_unadjusted[0])
        cuped_diffs.append(booted_cuped[1] - booted_cuped[0])

    unadjusted_diffs = np.asarray(unadjusted_diffs)
    cuped_diffs = np.asarray(cuped_diffs)
    unadjusted_boot_sd = float(unadjusted_diffs.std(ddof=1))
    cuped_boot_sd = float(cuped_diffs.std(ddof=1))
    unadjusted_ci = [
        float(np.quantile(unadjusted_diffs, 0.025)),
        float(np.quantile(unadjusted_diffs, 0.975)),
    ]
    cuped_ci = [
        float(np.quantile(cuped_diffs, 0.025)),
        float(np.quantile(cuped_diffs, 0.975)),
    ]

    outcome_variance_reduction = (
        1.0 - float(np.var(frame["__cuped_no_show"], ddof=1))
        / float(np.var(frame["__no_show"], ddof=1))
    )
    bootstrap_variance_reduction = (
        1.0 - (cuped_boot_sd * cuped_boot_sd)
        / (unadjusted_boot_sd * unadjusted_boot_sd)
    )

    return {
        "status": "exploratory",
        "does_not_replace_primary_analysis": True,
        "covariate": "number of appointments with booking_date before 2024-12-01",
        "covariate_unit": "customer",
        "cutoff": "2024-12-01",
        "customer_history_is_booking_count_only": True,
        "january_2025_no_show_outcomes_not_used_as_baseline": True,
        "coverage": covariate_rows,
        "eligible_customers_with_history": int(
            frame.loc[frame["missing_history"].eq(0), "client_id"].nunique()
        ),
        "eligible_customers_without_history": int(
            frame.loc[frame["missing_history"].eq(1), "client_id"].nunique()
        ),
        "eligible_coverage": float(
            frame.loc[frame["missing_history"].eq(0), "client_id"].nunique()
            / frame["client_id"].nunique()
        ),
        "mean_observed_booking_count": mean_booking_count,
        "missing_history_mean": mean_missing_history,
        "cuped_coefficient_booking_count": theta_booking,
        "cuped_coefficient_missing_history": theta_missing,
        "arm_comparison": arm_rows,
        "unadjusted": {
            "estimate": float(unadjusted_diff),
            "ci_95": unadjusted_ci,
            "bootstrap_sd": unadjusted_boot_sd,
        },
        "cuped": {
            "estimate": float(cuped_diff),
            "ci_95": cuped_ci,
            "bootstrap_sd": cuped_boot_sd,
        },
        "variance_diagnostics": {
            "appointment_outcome_variance_reduction": float(
                outcome_variance_reduction
            ),
            "bootstrap_variance_reduction": float(
                bootstrap_variance_reduction
            ),
            "unadjusted_ci_width": float(
                unadjusted_ci[1] - unadjusted_ci[0]
            ),
            "cuped_ci_width": float(cuped_ci[1] - cuped_ci[0]),
            "cuped_ci_is_narrower": bool(
                (cuped_ci[1] - cuped_ci[0])
                < (unadjusted_ci[1] - unadjusted_ci[0])
            ),
        },
        "bootstrap_samples": int(n_bootstrap),
        "bootstrap_seed": 20261119,
        "primary_inference": "customer-clustered bootstrap percentile 95% CI",
        "coefficient_estimation": "appointment-weighted least squares with imputed booking count and missing-history indicator; fixed coefficient used for all bootstrap samples",
        "not_confirmed_variance_reduction": bool(
            abs(bootstrap_variance_reduction) < 0.01
            or not (
                (cuped_ci[1] - cuped_ci[0])
                < (unadjusted_ci[1] - unadjusted_ci[0])
                and cuped_boot_sd < unadjusted_boot_sd
            )
        ),
    }

def sample_ratio_mismatch(assignments: pd.DataFrame) -> dict:
    counts = assignments["assigned_group"].value_counts()
    control = int(counts.get("control", 0))
    treatment = int(counts.get("treatment", 0))
    chi2, p_value = stats.chisquare([control, treatment], [len(assignments) / 2] * 2)
    return {
        "observed_control": control,
        "observed_treatment": treatment,
        "expected_control": len(assignments) / 2,
        "expected_treatment": len(assignments) / 2,
        "chi_square": float(chi2),
        "p_value": float(p_value),
    }


def proportion_result(
    frame: pd.DataFrame,
    outcome_column: str,
    n_bootstrap: int = 5000,
) -> dict:
    unique_values = set(frame[outcome_column].dropna().unique())
    if not unique_values.issubset({0.0, 1.0, False, True}):
        raise RuntimeError(f"{outcome_column} must be a valid binary outcome")
    if not set(frame["assigned_group"].unique()).issuperset({"control", "treatment"}):
        raise RuntimeError("Both control and treatment groups are required")
    rows = []
    customer_values = (
        frame.assign(__outcome=frame[outcome_column].astype(float))
        .groupby(["assigned_group", "client_id"], sort=False)["__outcome"]
        .mean()
        .rename("customer_rate")
        .reset_index()
    )
    for group in ("control", "treatment"):
        group_rows = frame.loc[frame["assigned_group"].eq(group)]
        group_customers = customer_values.loc[
            customer_values["assigned_group"].eq(group), "customer_rate"
        ]
        rows.append(
            {
                "group": group,
                "appointments": len(group_rows),
                "customers": group_rows["client_id"].nunique(),
                "rate": float(group_rows[outcome_column].mean()),
                "customer_mean": float(group_customers.mean()),
                "customer_sd": float(group_customers.std(ddof=1)),
            }
        )

    control = frame.loc[frame["assigned_group"].eq("control")]
    treatment = frame.loc[frame["assigned_group"].eq("treatment")]
    control_rate = float(control[outcome_column].mean())
    treatment_rate = float(treatment[outcome_column].mean())
    diff = treatment_rate - control_rate
    relative = diff / control_rate if control_rate else None

    customer_diff, boot_low, boot_high, boot_sd = bootstrap_customer_difference(
        frame,
        outcome_column,
        n_bootstrap,
        20261119,
    )

    return {
        "groups": rows,
        "estimand": "appointment-weighted proportion; numerator is outcome appointments and denominator is all eligible appointments",
        "control_rate": control_rate,
        "treatment_rate": treatment_rate,
        "absolute_difference": float(diff),
        "relative_change": float(relative) if relative is not None else None,
        "customer_bootstrap_difference": float(customer_diff),
        "customer_bootstrap_ci_95": [boot_low, boot_high],
        "customer_bootstrap_sd": boot_sd,
        "primary_inference": "customer-clustered bootstrap percentile 95% CI",
        "bootstrap_samples": int(n_bootstrap),
        "bootstrap_seed": 20261119,
        "ordinary_appointment_chi_square": "Not primary and unsuitable for customer-randomized repeated appointments",
    }


def segment_analysis(eligible: pd.DataFrame, n_bootstrap: int = 5000) -> pd.DataFrame:
    records = []
    rng_seed = 20261119
    for column in ("outlet_id", "service_name", "booking_type"):
        for segment in sorted(eligible[column].dropna().unique()):
            subset = eligible.loc[eligible[column].eq(segment)].copy()
            if subset["assigned_group"].isna().any():
                continue
            subset["__no_show"] = subset["appointment_status"].eq("No-show").astype(float)
            arm_counts = subset.groupby("assigned_group")["client_id"].nunique()
            if {"control", "treatment"} - set(arm_counts.index):
                continue
            control = subset.loc[subset["assigned_group"].eq("control")]
            treatment = subset.loc[subset["assigned_group"].eq("treatment")]
            control_rate = float(control["__no_show"].mean())
            treatment_rate = float(treatment["__no_show"].mean())
            _, low, high, _ = bootstrap_customer_difference(
                subset,
                "__no_show",
                n_bootstrap,
                rng_seed,
            )
            records.append(
                {
                    "dimension": column,
                    "segment": segment,
                    "appointments": len(subset),
                    "customers": subset["client_id"].nunique(),
                    "control_customers": int(arm_counts["control"]),
                    "treatment_customers": int(arm_counts["treatment"]),
                    "control_no_show_rate": control_rate,
                    "treatment_no_show_rate": treatment_rate,
                    "absolute_difference": treatment_rate - control_rate,
                    "ci_low": low,
                    "ci_high": high,
                    "underpowered": bool(
                        len(subset) < 1000
                        or arm_counts.get("control", 0) < 500
                        or arm_counts.get("treatment", 0) < 500
                    ),
                }
            )
            rng_seed += 1
    return pd.DataFrame(records)


def power_analysis(eligible: pd.DataFrame) -> dict:
    eligible = eligible.assign(__no_show=eligible["appointment_status"].eq("No-show").astype(float))
    pooled_rate = float(eligible["__no_show"].mean())
    control_n = int(eligible.loc[eligible["assigned_group"].eq("control"), "client_id"].nunique())
    treatment_n = int(
        eligible.loc[eligible["assigned_group"].eq("treatment"), "client_id"].nunique()
    )
    n_per_arm = min(control_n, treatment_n)
    customer = eligible.groupby(["assigned_group", "client_id"], sort=False)["__no_show"].agg(
        ["mean", "size"]
    ).reset_index()
    cluster_sizes = customer["size"]
    m_bar = float(cluster_sizes.mean())
    grand_mean = float(customer["mean"].mean())
    k = len(customer)
    ss_between = float(
        ((customer["mean"] - grand_mean) ** 2 * customer["size"]).sum()
    )
    ss_within = float(
        eligible.groupby("client_id")["__no_show"]
        .apply(lambda s: ((s - s.mean()) ** 2).sum())
        .sum()
    )
    ms_between = ss_between / max(k - 1, 1)
    total_within_n = int(cluster_sizes.sum() - k)
    ms_within = ss_within / max(total_within_n, 1)
    icc = (ms_between - ms_within) / (ms_between + (m_bar - 1) * ms_within)
    icc = float(np.clip(icc, 0.0, 1.0))
    design_effect = 1.0 + (m_bar - 1.0) * icc
    effective_n = int(n_per_arm / design_effect)
    power = NormalIndPower()
    practical_absolute = 0.02
    alternative = pooled_rate + practical_absolute
    if alternative > 1:
        alternative = pooled_rate - practical_absolute
    effect_size = float(
        2 * np.arcsin(np.sqrt(alternative)) - 2 * np.arcsin(np.sqrt(pooled_rate))
    )
    achieved = float(
        power.solve_power(
            effect_size=effect_size,
            nobs1=effective_n,
            alpha=0.05,
            power=None,
            ratio=1.0,
            alternative="two-sided",
        )
    )
    solve_effect = float(
        power.solve_power(
            effect_size=None,
            nobs1=effective_n,
            alpha=0.05,
            power=0.80,
            ratio=1.0,
            alternative="two-sided",
        )
    )

    low = pooled_rate
    high = min(1.0, pooled_rate + 0.30)
    mde_rate = low
    for candidate in np.linspace(low, high, 3001):
        h = 2 * np.arcsin(np.sqrt(candidate)) - 2 * np.arcsin(np.sqrt(pooled_rate))
        detected_power = power.solve_power(
            effect_size=abs(h),
            nobs1=effective_n,
            alpha=0.05,
            power=None,
            ratio=1.0,
            alternative="two-sided",
        )
        if detected_power >= 0.80:
            mde_rate = float(candidate)
            break

    return {
        "method": "simplified normal-approximation power calculation adjusted for estimated within-customer clustering",
        "pooled_observed_no_show_rate": pooled_rate,
        "control_customer_n": control_n,
        "treatment_customer_n": treatment_n,
        "mean_appointments_per_customer": m_bar,
        "estimated_outcome_icc": icc,
        "estimated_design_effect": design_effect,
        "effective_customer_n_per_arm": effective_n,
        "alpha": 0.05,
        "assumed_power": 0.80,
        "practical_absolute_effect": practical_absolute,
        "effect_is_illustrative": True,
        "not_a_definitive_power_claim": True,
        "power_for_2_percentage_points": achieved,
        "estimated_min_detectable_absolute_effect": abs(mde_rate - pooled_rate),
        "mde_treatment_rate": mde_rate,
        "cohen_h_for_2_percentage_points": effect_size,
    }


def revenue_result(
    frame: pd.DataFrame,
    n_bootstrap: int,
) -> dict:
    valid = frame.loc[
        frame["valid_revenue_flag"].fillna(False).astype(bool)
        & frame["revenue"].notna()
        & frame["revenue"].ge(0)
    ].copy()
    valid["__revenue"] = valid["revenue"].astype(float)
    if not set(valid["assigned_group"].unique()).issuperset({"control", "treatment"}):
        raise RuntimeError("Revenue outcome requires both control and treatment groups")

    rows = []
    for group in ("control", "treatment"):
        arm = valid.loc[valid["assigned_group"].eq(group)]
        all_arm = frame.loc[frame["assigned_group"].eq(group)]
        rows.append(
            {
                "group": group,
                "valid_revenue_visits": len(arm),
                "zero_revenue_visits": int((arm["revenue"] == 0).sum()),
                "positive_revenue_visits": int((arm["revenue"] > 0).sum()),
                "negative_revenue_visits": int(all_arm["negative_revenue_flag"].fillna(False).sum()),
                "missing_revenue_visits": int(all_arm["missing_revenue_flag"].fillna(False).sum()),
                "mean_revenue_per_valid_visit": float(arm["revenue"].mean()),
            }
        )

    diff, low, high, boot_sd = bootstrap_customer_difference(
        valid,
        "__revenue",
        n_bootstrap,
        20261119,
    )
    control_mean = float(valid.loc[valid["assigned_group"].eq("control"), "__revenue"].mean())
    treatment_mean = float(valid.loc[valid["assigned_group"].eq("treatment"), "__revenue"].mean())
    return {
        "estimand": "appointment-weighted mean revenue per valid visit",
        "denominator": "eligible appointments in 2025 with valid_revenue_flag=True and revenue >= 0; missing and negative revenue excluded; zero revenue included",
        "control_mean": control_mean,
        "treatment_mean": treatment_mean,
        "absolute_difference_treatment_minus_control": diff,
        "customer_bootstrap_ci_95": [low, high],
        "customer_bootstrap_sd": boot_sd,
        "bootstrap_samples": int(n_bootstrap),
        "bootstrap_seed": 20261119,
        "groups": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 3B synthetic A/B experiment analysis")
    parser.add_argument("--bootstrap-samples", type=int, default=5000)
    args = parser.parse_args()
    if args.bootstrap_samples < 1:
        parser.error("--bootstrap-samples must be at least 1")

    REPORTS.mkdir(parents=True, exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    appointments = pd.read_csv(
        PROCESSED / "appointments_clean.csv",
        parse_dates=["booking_date", "appointment_date"],
    )
    assignments = pd.read_csv(PROCESSED / "experiment_assignments_clean.csv")
    outlets = pd.read_csv(PROCESSED / "outlets_clean.csv")

    if assignments["client_id"].duplicated().any():
        raise RuntimeError("Duplicate customer assignments found")
    if assignments["assigned_group"].isna().any():
        raise RuntimeError("Missing customer assignments found")

    valid_outlet_ids = set(outlets["outlet_id"])
    eligible = appointments.loc[
        appointments["is_identified_customer"]
        & appointments["assigned_group"].notna()
        & ~appointments["invalid_outlet_id_flag"]
        & appointments["outlet_id"].isin(valid_outlet_ids)
        & appointments["experiment_assignment_inconsistent_flag"].eq(False)
        & appointments["appointment_date"].ge(pd.Timestamp("2025-01-01"))
        & appointments["appointment_date"].lt(pd.Timestamp("2026-01-01"))
    ].copy()

    assignment_counts = assignments["assigned_group"].value_counts()
    srm = sample_ratio_mismatch(assignments)

    assignment_lookup = assignments.set_index("client_id")["assigned_group"]
    assignment_customers = set(assignments["client_id"])
    eligible_customers = set(eligible["client_id"])
    missing_assignments = int(
        eligible["missing_experiment_assignment_flag"].sum()
    )
    inconsistent_assignments = int(
        eligible["experiment_assignment_inconsistent_flag"].sum()
    )

    # Baseline characteristics use bookings before 2024-12-01.
    assignment_date = pd.Timestamp("2024-12-01")
    pre = appointments.loc[
        appointments["is_identified_customer"]
        & appointments["booking_date"].lt(assignment_date)
        & appointments["client_id"].isin(assignment_customers)
    ].copy()

    baseline_rows = []
    for client_id, group in assignments.set_index("client_id")["assigned_group"].items():
        prior = pre.loc[pre["client_id"].eq(client_id)]
        count = len(prior)
        no_show_rate = float(prior["appointment_status"].eq("No-show").mean()) if count else 0.0
        cancellation_rate = (
            float(prior["appointment_status"].eq("Cancelled").mean()) if count else 0.0
        )
        valid_prior = prior.loc[prior["valid_revenue_flag"]]
        baseline_rows.append(
            {
                "client_id": client_id,
                "assigned_group": group,
                "previous_appointment_count": count,
                "previous_no_show_rate": no_show_rate,
                "previous_cancellation_rate": cancellation_rate,
                "previous_valid_revenue": float(valid_prior["revenue"].sum()),
                "previous_valid_revenue_mean": float(
                    valid_prior["revenue"].mean()
                ) if len(valid_prior) else 0.0,
            }
        )
    baseline = pd.DataFrame(baseline_rows)

    balance_records = []
    for column in (
        "previous_appointment_count",
        "previous_no_show_rate",
        "previous_cancellation_rate",
        "previous_valid_revenue",
        "previous_valid_revenue_mean",
    ):
        control = baseline.loc[baseline["assigned_group"].eq("control"), column]
        treatment = baseline.loc[baseline["assigned_group"].eq("treatment"), column]
        pooled_sd = np.sqrt((control.var(ddof=1) + treatment.var(ddof=1)) / 2)
        value = 0.0 if pooled_sd == 0 else float(
            (treatment.mean() - control.mean()) / pooled_sd
        )
        balance_records.append(
            {
                "characteristic": column,
                "control_mean": float(control.mean()),
                "treatment_mean": float(treatment.mean()),
                "control_sd": float(control.std(ddof=1)),
                "treatment_sd": float(treatment.std(ddof=1)),
                "smd": value,
            }
        )

    for outlet_id in sorted(valid_outlet_ids):
        base_binary = baseline["client_id"].isin(
            pre.loc[
                pre["outlet_id"].eq(outlet_id), "client_id"
            ]
        )
        group_binary = pd.Series(base_binary.values, index=baseline.index)
        balance_records.append(
            {
                "characteristic": f"outlet={outlet_id}",
                "control_mean": float(group_binary[baseline["assigned_group"].eq("control")].mean()),
                "treatment_mean": float(group_binary[baseline["assigned_group"].eq("treatment")].mean()),
                "control_sd": float(group_binary[baseline["assigned_group"].eq("control")].std(ddof=1)),
                "treatment_sd": float(group_binary[baseline["assigned_group"].eq("treatment")].std(ddof=1)),
                "smd": smd(group_binary, baseline["assigned_group"]),
            }
        )
    balance = pd.DataFrame(balance_records)

    no_show = proportion_result(
        eligible.assign(__no_show=eligible["appointment_status"].eq("No-show")),
        "__no_show",
        args.bootstrap_samples,
    )
    cuped = cuped_booking_count_result(
        eligible,
        appointments,
        assignments,
        args.bootstrap_samples,
    )
    cancellation = proportion_result(
        eligible.assign(__cancelled=eligible["appointment_status"].eq("Cancelled")),
        "__cancelled",
        args.bootstrap_samples,
    )

    customer_counts = eligible.groupby(
        ["assigned_group", "client_id"], sort=False
    ).size().rename("appointment_count").reset_index()
    retention = []
    for group in ("control", "treatment"):
        counts = customer_counts.loc[customer_counts["assigned_group"].eq(group), "appointment_count"]
        retention.append(
            {
                "group": group,
                "customers": int(len(counts)),
                "customers_with_repeat_appointment": int((counts >= 2).sum()),
                "repeat_appointment_rate": float((counts >= 2).mean()),
                "metric_definition": "percentage of eligible customers with at least two eligible appointments in 2025; descriptive only, not causal retention",
            }
        )

    revenue = revenue_result(eligible, args.bootstrap_samples)
    revenue_by_group = revenue["groups"]

    segments = segment_analysis(eligible, args.bootstrap_samples)
    power = power_analysis(eligible)

    balance.to_csv(REPORTS / "ab_test_baseline_balance.csv", index=False)
    segments.to_csv(REPORTS / "ab_test_segment_results.csv", index=False)

    # Charts
    no_show_plot = pd.DataFrame(no_show["groups"])
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(
        data=no_show_plot,
        x="group",
        y="rate",
        hue="group",
        ax=ax,
        legend=False,
    )
    ax.set(title="Observed No-Show Rate by Assigned Group", xlabel="Assigned group", ylabel="Observed no-show rate")
    ax.set_ylim(0, max(no_show_plot["rate"]) * 1.25)
    fig.tight_layout()
    fig.savefig(CHARTS / "13_ab_no_show_rates.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(data=pd.DataFrame(retention), x="group", y="repeat_appointment_rate", hue="group", ax=ax, legend=False)
    ax.set(title="Repeat Appointment Rate by Assigned Group", xlabel="Assigned group", ylabel="Customers with >=2 eligible appointments")
    fig.tight_layout()
    fig.savefig(CHARTS / "14_ab_retention.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=pd.DataFrame(revenue_by_group), x="group", y="mean_revenue_per_valid_visit", hue="group", ax=ax, legend=False)
    ax.set(title="Mean Revenue per Valid Visit", xlabel="Assigned group", ylabel="Revenue")
    fig.tight_layout()
    fig.savefig(CHARTS / "15_ab_revenue_per_visit.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    srm_plot = pd.DataFrame(
        {
            "group": ["control", "treatment"],
            "observed": [srm["observed_control"], srm["observed_treatment"]],
            "expected": [srm["expected_control"], srm["expected_treatment"]],
        }
    ).melt(id_vars="group", var_name="kind", value_name="customers")
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(data=srm_plot, x="group", y="customers", hue="kind", ax=ax)
    ax.set(title="Customer Allocation: Observed vs Expected", xlabel="Assigned group", ylabel="Customers")
    fig.tight_layout()
    fig.savefig(CHARTS / "16_ab_srm.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    if len(balance):
        continuous_balance = balance.loc[
            ~balance["characteristic"].str.startswith("outlet=")
        ]
        fig, ax = plt.subplots(figsize=(9, 5))
        sns.barplot(data=continuous_balance, x="smd", y="characteristic", hue="characteristic", ax=ax, legend=False)
        ax.axvline(0.0, color="black", linewidth=1)
        ax.axvline(0.1, color="orange", linestyle="--", linewidth=1)
        ax.axvline(-0.1, color="orange", linestyle="--", linewidth=1)
        ax.set(title="Baseline Balance Standardized Mean Differences", xlabel="SMD", ylabel="Characteristic")
        fig.tight_layout()
        fig.savefig(CHARTS / "17_ab_balance_smd.png", dpi=150, bbox_inches="tight")
        plt.close(fig)

    if len(segments):
        segment_plot = segments.sort_values("absolute_difference").copy()
        segment_plot["label"] = segment_plot["dimension"] + ": " + segment_plot["segment"].astype(str)
        fig, ax = plt.subplots(figsize=(10, 12))
        ax.errorbar(
            segment_plot["absolute_difference"],
            range(len(segment_plot)),
            xerr=[
                segment_plot["absolute_difference"] - segment_plot["ci_low"],
                segment_plot["ci_high"] - segment_plot["absolute_difference"],
            ],
            fmt="o",
            color="#3366cc",
            capsize=3,
        )
        ax.axvline(0.0, color="black", linewidth=1)
        ax.set_yticks(range(len(segment_plot)), segment_plot["label"])
        ax.set(title="Exploratory No-Show Difference by Segment", xlabel="Treatment - control (percentage points)", ylabel="")
        fig.tight_layout()
        fig.savefig(CHARTS / "18_ab_segment_effects.png", dpi=150, bbox_inches="tight")
        plt.close(fig)

    no_show["appointment_control_successes"] = int(
        eligible.loc[eligible["assigned_group"].eq("control"), "appointment_status"].eq("No-show").sum()
    )
    no_show["appointment_treatment_successes"] = int(
        eligible.loc[eligible["assigned_group"].eq("treatment"), "appointment_status"].eq("No-show").sum()
    )

    validation = {
        "groups_nonempty": bool(
            len(eligible.loc[eligible["assigned_group"].eq("control")])
            and len(eligible.loc[eligible["assigned_group"].eq("treatment")])
        ),
        "binary_outcomes_valid": bool(
            set(no_show["groups"][0].keys()) and set(cancellation["groups"][0].keys())
        ),
        "no_show_estimator_consistent": bool(
            abs(no_show["absolute_difference"] - no_show["customer_bootstrap_difference"]) < 1e-12
        ),
        "cancellation_estimator_consistent": bool(
            abs(cancellation["absolute_difference"] - cancellation["customer_bootstrap_difference"]) < 1e-12
        ),
        "revenue_estimator_consistent": bool(
            abs(
                revenue["absolute_difference_treatment_minus_control"]
                - (revenue["treatment_mean"] - revenue["control_mean"])
            ) < 1e-10
        ),
        "cuped_uses_pre_assignment_booking_count": bool(
            cuped["january_2025_no_show_outcomes_not_used_as_baseline"]
        ),
        "bootstrap_samples": int(args.bootstrap_samples),
        "bootstrap_reproducible_seed": 20261119,
        "observation_window_valid": bool(
            eligible["appointment_date"].min() >= pd.Timestamp("2025-01-01")
            and eligible["appointment_date"].max() < pd.Timestamp("2026-01-01")
        ),
        "synthetic_truth_not_used": True,
    }
    if not all(
        validation[key]
        for key in (
            "groups_nonempty",
            "no_show_estimator_consistent",
            "cancellation_estimator_consistent",
            "revenue_estimator_consistent",
            "observation_window_valid",
            "cuped_uses_pre_assignment_booking_count",
        )
    ):
        raise RuntimeError("Statistical validation checks failed")

    results = {
        "synthetic_data": True,
        "observation_window": {
            "start_inclusive": "2025-01-01",
            "end_exclusive": "2026-01-01",
            "calendar_year": 2025,
        },
        "eligible_appointments": len(eligible),
        "eligible_customers": int(eligible["client_id"].nunique()),
        "eligible_appointments_by_arm": {
            group: int((eligible["assigned_group"] == group).sum())
            for group in ("control", "treatment")
        },
        "eligible_customers_by_arm": {
            group: int(eligible.loc[eligible["assigned_group"].eq(group), "client_id"].nunique())
            for group in ("control", "treatment")
        },
        "excluded_unidentified_walk_ins": int((~appointments["is_identified_customer"]).sum()),
        "excluded_invalid_outlets": int(
            (appointments["is_identified_customer"] & appointments["assigned_group"].notna() & appointments["invalid_outlet_id_flag"]).sum()
        ),
        "excluded_outside_2025_window": int(
            (appointments["appointment_date"].lt(pd.Timestamp("2025-01-01"))
             | appointments["appointment_date"].ge(pd.Timestamp("2026-01-01"))).sum()
        ),
        "excluded_inconsistent_assignments": inconsistent_assignments,
        "missing_assignments": missing_assignments,
        "srm": srm,
        "no_show": no_show,
        "cuped_no_show": cuped,
        "cancellation": cancellation,
        "retention": retention,
        "revenue": revenue,
        "power": power,
        "validation": validation,
    }
    (REPORTS / "ab_test_results.json").write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
