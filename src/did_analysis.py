from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "processed" / "historical_did_clean.csv"
REPORTS = ROOT / "reports"
CHARTS = REPORTS / "charts"
INFERENCE_DESCRIPTION = (
    "Conventional estimates use outlet-clustered HC1 covariance; "
    "wild-bootstrap calculations are separate outlet-level sensitivities only"
)
WILD_BOOTSTRAP_REPLICATES = 9999
WILD_BOOTSTRAP_SEED = 20261130


def cluster_model(
    frame: pd.DataFrame,
    outcome: str,
    formula: str,
    weights: str | None = None,
):
    model_frame = frame.copy()
    model_frame["_outcome"] = model_frame[outcome]
    formula = formula.replace(outcome, "_outcome")
    if weights:
        model = smf.wls(formula, data=model_frame, weights=model_frame[weights])
    else:
        model = smf.ols(formula, data=model_frame)
    return model.fit(cov_type="cluster", cov_kwds={"groups": model_frame["outlet_id"]})


def coefficient_row(result, term: str) -> dict:
    ci = result.conf_int().loc[term]
    pvalue = float(result.pvalues.loc[term])
    return {
        "coefficient": float(result.params.loc[term]),
        "std_error_cluster_outlet": float(result.bse.loc[term]),
        "ci_95_low": float(ci.iloc[0]),
        "ci_95_high": float(ci.iloc[1]),
        "p_value_cluster_outlet": pvalue,
    }


def validate_panel(frame: pd.DataFrame) -> dict:
    duplicate_count = int(frame.duplicated(["outlet_id", "month"]).sum())
    invalid_no_show = frame[
        frame["appointment_count"].le(0)
        | frame["no_show_count"].lt(0)
        | frame["no_show_count"].gt(frame["appointment_count"])
    ]

    month_counts = frame.groupby("month")["outlet_id"].nunique()
    outlet_counts = frame.groupby("outlet_id")["month"].nunique()
    region_outlets = (
        frame.groupby(["region_group", "treatment_region"])["outlet_id"]
        .nunique()
        .to_dict()
    )
    assignment_units = (
        frame[["region_group", "treatment_region"]]
        .drop_duplicates()
        .groupby("treatment_region")["region_group"]
        .nunique()
        .to_dict()
    )
    assignment_outlets = (
        frame[["region_group", "treatment_region", "outlet_id"]]
        .drop_duplicates()
        .groupby(["region_group", "treatment_region"])["outlet_id"]
        .nunique()
        .to_dict()
    )
    regions_by_assignment = frame.groupby("region_group")["treatment_region"].nunique()
    region_assignment_design = {}
    for region, group in frame.groupby("region_group"):
        treatment_values = group["treatment_region"].dropna().unique()
        region_assignment_design[str(region)] = {
            "treatment_region": int(treatment_values[0]) if len(treatment_values) == 1 else None,
            "outlet_count": int(group["outlet_id"].nunique()),
        }

    return {
        "rows": int(len(frame)),
        "columns": frame.columns.tolist(),
        "outlet_count": int(frame["outlet_id"].nunique()),
        "month_count": int(frame["month"].nunique()),
        "start_month": frame["month"].min().strftime("%Y-%m-%d"),
        "end_month": frame["month"].max().strftime("%Y-%m-%d"),
        "outlet_month_duplicates": duplicate_count,
        "missing_by_column": {k: int(v) for k, v in frame.isna().sum().items()},
        "invalid_no_show_rows": int(len(invalid_no_show)),
        "month_outlet_coverage_min": int(month_counts.min()),
        "month_outlet_coverage_max": int(month_counts.max()),
        "outlet_month_coverage_min": int(outlet_counts.min()),
        "outlet_month_coverage_max": int(outlet_counts.max()),
        "region_outlet_counts": {str(k): int(v) for k, v in region_outlets.items()},
        "treatment_assignment_unit": "region_group",
        "independent_assignment_unit_count": int(sum(assignment_units.values())),
        "independent_assignment_units_by_group": {
            str(k): int(v) for k, v in assignment_units.items()
        },
        "outlets_by_assignment_region": {
            str(k): int(v) for k, v in assignment_outlets.items()
        },
        "region_assignment_design": region_assignment_design,
        "region_treatment_assignment_consistent": bool(regions_by_assignment.le(1).all()),
        "post_period_counts": {
            str(k): int(v)
            for k, v in frame.groupby("post_intervention").size().items()
        },
    }


def monthly_group_averages(frame: pd.DataFrame) -> pd.DataFrame:
    return (
        frame.groupby(["month", "region_group", "treatment_region"], as_index=False)
        .agg(
            no_show_rate=("no_show_rate", "mean"),
            revenue_per_visit=("revenue_per_visit", "mean"),
            appointment_count=("appointment_count", "sum"),
            no_show_count=("no_show_count", "sum"),
        )
        .sort_values(["month", "treatment_region"])
    )


def basic_did(frame: pd.DataFrame, outcome: str, weights: str | None = None) -> tuple[dict, object]:
    period = (
        frame.groupby(["treatment_region", "post_intervention"])[outcome]
        .mean()
        .rename("value")
        .reset_index()
    )
    pivot = period.pivot(index="post_intervention", columns="treatment_region", values="value")
    pre_control = float(pivot.loc[0, 0])
    pre_treatment = float(pivot.loc[0, 1])
    post_control = float(pivot.loc[1, 0])
    post_treatment = float(pivot.loc[1, 1])
    descriptive = (post_treatment - post_control) - (pre_treatment - pre_control)

    frame = frame.copy()
    frame["_post"] = frame["post_intervention"].astype(int)
    frame["_treated"] = frame["treatment_region"].astype(int)
    result = cluster_model(
        frame,
        outcome,
        "_outcome ~ C(outlet_id) + C(month) + _post:_treated",
        weights,
    )
    estimate = coefficient_row(result, "_post:_treated")
    estimate.update(
        {
            "descriptive_2x2_did": descriptive,
            "pre_control_mean": pre_control,
            "pre_treatment_mean": pre_treatment,
            "post_control_mean": post_control,
            "post_treatment_mean": post_treatment,
            "outcome": outcome,
            "weighted_by": weights,
            "specification": "outlet fixed effects + month fixed effects + treatment-by-post interaction",
        }
    )
    return estimate, result


def parallel_trends(frame: pd.DataFrame) -> dict:
    pre = frame.loc[frame["post_intervention"].eq(0)].copy()
    pre["_month_index"] = (
        pre["month"].rank(method="dense").astype(int) - 1
    )
    result = cluster_model(
        pre,
        "no_show_rate",
        "_outcome ~ treatment_region * _month_index",
    )
    result_wls = cluster_model(
        pre,
        "no_show_rate",
        "_outcome ~ treatment_region * _month_index",
        "appointment_count",
    )

    unweighted = coefficient_row(result, "treatment_region:_month_index")
    weighted = coefficient_row(result_wls, "treatment_region:_month_index")
    pre["_relative_month"] = pre["_month_index"] - pre["_month_index"].min()
    observed_slope = (
        pre.groupby(["treatment_region", "_relative_month"])["no_show_rate"]
        .mean()
        .reset_index()
    )
    treated = observed_slope.loc[observed_slope["treatment_region"].eq(1)]
    control = observed_slope.loc[observed_slope["treatment_region"].eq(0)]
    return {
        "model": "Pre-intervention no-show rate on linear month trend and treatment-region interaction",
        "unweighted": unweighted,
        "appointment_count_weighted": weighted,
        "interpretation": (
            "A small p-value is evidence against equal linear pre-trends; "
            "a non-significant p-value does not prove parallel trends."
        ),
    }


def event_study(frame: pd.DataFrame, outcome: str) -> tuple[pd.DataFrame, dict]:
    frame = frame.copy()
    month_values = sorted(frame["month"].unique())
    intervention_month = pd.Timestamp("2025-01-01")
    month_index = {month: i for i, month in enumerate(month_values)}
    frame["_relative"] = frame["month"].map(lambda value: month_index[value] - month_index[intervention_month])
    frame["_treated"] = frame["treatment_region"].astype(int)

    terms = []
    for relative in sorted(frame["_relative"].unique()):
        if relative == -1:
            continue
        name = f"_event_{relative}".replace("-", "m")
        frame[name] = ((frame["_relative"].eq(relative)) & (frame["_treated"].eq(1))).astype(int)
        terms.append(name)

    formula = "C(outlet_id) + C(month)" + "".join(f" + {term}" for term in terms)
    result = cluster_model(frame, outcome, f"_outcome ~ {formula}")

    rows = []
    for relative in sorted(frame["_relative"].unique()):
        if relative == -1:
            term = None
            rows.append(
                {
                    "relative_month": relative,
                    "coefficient": 0.0,
                    "ci_95_low": 0.0,
                    "ci_95_high": 0.0,
                    "p_value_cluster_outlet": None,
                    "reference": True,
                }
            )
        else:
            term = f"_event_{relative}".replace("-", "m")
            ci = result.conf_int().loc[term]
            rows.append(
                {
                    "relative_month": relative,
                    "coefficient": float(result.params.loc[term]),
                    "std_error_cluster_outlet": float(result.bse.loc[term]),
                    "ci_95_low": float(ci.iloc[0]),
                    "ci_95_high": float(ci.iloc[1]),
                    "p_value_cluster_outlet": float(result.pvalues.loc[term]),
                    "reference": False,
                }
            )
    event = pd.DataFrame(rows).sort_values("relative_month")
    summary = {
        "reference_relative_month": -1,
        "specification": "outlet fixed effects + month fixed effects + treatment-by-relative-month interactions",
        "covariance": "outlet-clustered",
        "pre_reference_coefficients": event.loc[event["relative_month"] < -1].to_dict("records"),
    }
    return event, summary


def placebo_test(frame: pd.DataFrame) -> dict:
    pre = frame.loc[
        frame["post_intervention"].eq(0)
        & frame["month"].lt(pd.Timestamp("2025-01-01"))
    ].copy()
    fake_cutoff = pd.Timestamp("2024-07-01")
    pre["_fake_post"] = (pre["month"] >= fake_cutoff).astype(int)
    pre["_fake_interaction"] = pre["_fake_post"] * pre["treatment_region"]
    result = cluster_model(
        pre,
        "no_show_rate",
        "_outcome ~ C(outlet_id) + C(month) + _fake_interaction",
    )
    estimate = coefficient_row(result, "_fake_interaction")
    estimate.update(
        {
            "fake_cutoff": fake_cutoff.strftime("%Y-%m-%d"),
            "observed_months": int(pre["month"].nunique()),
        }
    )
    return estimate


def leave_one_out(frame: pd.DataFrame) -> pd.DataFrame:
    records = []
    for omitted in sorted(frame["outlet_id"].unique()):
        subset = frame.loc[frame["outlet_id"].ne(omitted)]
        estimate, _ = basic_did(subset, "no_show_rate")
        records.append(
            {
                "omitted_outlet": omitted,
                "coefficient": estimate["coefficient"],
                "ci_95_low": estimate["ci_95_low"],
                "ci_95_high": estimate["ci_95_high"],
            }
        )
    return pd.DataFrame(records)


def wild_cluster_bootstrap(
    frame: pd.DataFrame,
    outcome: str,
    replicates: int = WILD_BOOTSTRAP_REPLICATES,
    seed: int = WILD_BOOTSTRAP_SEED,
) -> dict:
    """Run outlet-cluster wild bootstrap-t null sensitivities, not a causal CI."""
    model_frame = frame.copy()
    model_frame["_outcome"] = model_frame[outcome]
    model_frame["_post"] = model_frame["post_intervention"].astype(int)
    model_frame["_treated"] = model_frame["treatment_region"].astype(int)

    restricted_model = smf.ols(
        "_outcome ~ C(outlet_id) + C(month)",
        data=model_frame,
    )
    restricted = restricted_model.fit()
    null_fitted = np.asarray(restricted.fittedvalues, dtype=float)
    null_residual = np.asarray(restricted.resid, dtype=float)
    leverage = np.asarray(restricted.get_influence().hat_matrix_diag, dtype=float)

    observed = cluster_model(
        model_frame,
        outcome,
        "_outcome ~ C(outlet_id) + C(month) + _post:_treated",
    )
    observed_beta = float(observed.params["_post:_treated"])
    observed_se = float(observed.bse["_post:_treated"])
    observed_t = observed_beta / observed_se

    clusters, cluster_codes = np.unique(
        model_frame["outlet_id"].to_numpy(), return_inverse=True
    )
    full_model = smf.ols(
        "_outcome ~ C(outlet_id) + C(month) + _post:_treated",
        data=model_frame,
    )
    design = np.asarray(full_model.exog, dtype=float)
    term_index = full_model.exog_names.index("_post:_treated")
    inverse_crossproduct = np.linalg.pinv(design.T @ design)
    n_observations, n_parameters = design.shape
    n_clusters = len(clusters)
    covariance_correction = (
        n_clusters / (n_clusters - 1)
        * (n_observations - 1) / (n_observations - n_parameters)
    )
    cluster_rows = [np.flatnonzero(cluster_codes == i) for i in range(n_clusters)]
    observed_design_beta = inverse_crossproduct @ (
        design.T @ model_frame["_outcome"].to_numpy(dtype=float)
    )
    observed_design_residual = (
        model_frame["_outcome"].to_numpy(dtype=float) - design @ observed_design_beta
    )
    observed_cluster_scores = np.vstack(
        [
            design[rows].T @ observed_design_residual[rows]
            for rows in cluster_rows
        ]
    )
    observed_design_covariance = (
        covariance_correction
        * inverse_crossproduct
        @ (observed_cluster_scores.T @ observed_cluster_scores)
        @ inverse_crossproduct
    )
    observed_design_se = float(
        np.sqrt(observed_design_covariance[term_index, term_index])
    )
    if not np.isclose(observed_design_se, observed_se, rtol=1e-8, atol=1e-12):
        raise RuntimeError(
            "Bootstrap covariance does not reproduce the conventional outlet-clustered SE"
        )

    def bootstrap_method(method: str, leverage_adjustment: bool, method_seed: int) -> dict:
        rng = np.random.default_rng(method_seed)
        residuals = (
            null_residual / np.sqrt(np.maximum(1.0 - leverage, 1e-12))
            if leverage_adjustment
            else null_residual
        )
        coefficients = []
        t_statistics = []
        invalid_draw_count = 0
        webb_weights = np.array(
            [-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)]
        )

        for _ in range(replicates):
            if method == "Rademacher":
                weights = rng.choice(np.array([-1.0, 1.0]), size=n_clusters)
            elif method == "Webb six-point":
                weights = rng.choice(webb_weights, size=n_clusters)
            else:
                raise ValueError(f"Unknown wild bootstrap method: {method}")

            bootstrap_outcome = null_fitted + residuals * weights[cluster_codes]
            beta_vector = inverse_crossproduct @ (design.T @ bootstrap_outcome)
            beta = float(beta_vector[term_index])
            bootstrap_residual = bootstrap_outcome - design @ beta_vector

            cluster_scores = np.vstack(
                [
                    design[rows].T @ bootstrap_residual[rows]
                    for rows in cluster_rows
                ]
            )
            meat = cluster_scores.T @ cluster_scores
            covariance = (
                covariance_correction
                * inverse_crossproduct
                @ meat
                @ inverse_crossproduct
            )
            variance = float(covariance[term_index, term_index])
            se = float(np.sqrt(variance)) if variance >= 0 else float("nan")
            t_statistic = beta / se if np.isfinite(se) and se > 0 else float("nan")

            if np.isfinite(beta) and np.isfinite(t_statistic):
                coefficients.append(beta)
                t_statistics.append(t_statistic)
            else:
                invalid_draw_count += 1

        coefficients = np.asarray(coefficients, dtype=float)
        t_statistics = np.asarray(t_statistics, dtype=float)
        valid_draw_count = int(len(t_statistics))
        if valid_draw_count == 0:
            raise RuntimeError(f"No valid bootstrap draws for {method}")

        exceedances = int(np.sum(np.abs(t_statistics) >= abs(observed_t)))
        return {
            "method": f"{method} wild-cluster bootstrap-t under restricted null",
            "residual_adjustment": (
                "HC2 observation-level restricted residual adjustment"
                if leverage_adjustment
                else "none"
            ),
            "seed": int(method_seed),
            "replicates_requested": int(replicates),
            "valid_draw_count": valid_draw_count,
            "invalid_draw_count": invalid_draw_count,
            "bootstrap_p_value_two_sided": float(
                (exceedances + 1) / (valid_draw_count + 1)
            ),
            "exceedances": exceedances,
            "observed_t": float(observed_t),
            "bootstrap_covariance_reproduces_observed_se": True,
            "null_distribution_coefficient_2_5_percentile": float(
                np.quantile(coefficients, 0.025)
            ),
            "null_distribution_coefficient_97_5_percentile": float(
                np.quantile(coefficients, 0.975)
            ),
            "null_distribution_t_2_5_percentile": float(
                np.quantile(t_statistics, 0.025)
            ),
            "null_distribution_t_97_5_percentile": float(
                np.quantile(t_statistics, 0.975)
            ),
            "bootstrap_coefficient_min": float(coefficients.min()),
            "bootstrap_coefficient_max": float(coefficients.max()),
        }

    methods = {
        "rademacher_unadjusted": bootstrap_method("Rademacher", False, seed),
        "rademacher_hc2": bootstrap_method("Rademacher", True, seed + 1),
        "webb_six_point_hc2": bootstrap_method("Webb six-point", True, seed + 2),
    }
    assignment_units_by_group = (
        frame[["region_group", "treatment_region"]]
        .drop_duplicates()
        .groupby("treatment_region")["region_group"]
        .nunique()
        .to_dict()
    )

    return {
        "estimand_coefficient": observed_beta,
        "estimand_clustered_standard_error": observed_se,
        "inference_status": (
            "Sensitivity calculations only. Treatment is assigned at region level "
            "with one treated and one comparison region, so reliable treatment-level "
            "causal inference is not identifiable."
        ),
        "cluster_variable": "outlet_id",
        "cluster_count": int(n_clusters),
        "treatment_assignment_unit": "region_group",
        "treatment_assignment_units_by_group": {
            "comparison": int(assignment_units_by_group.get(0, 0)),
            "treatment": int(assignment_units_by_group.get(1, 0)),
        },
        "replicates": int(replicates),
        "seed": int(seed),
        "observed_t": float(observed_t),
        "null_distribution_quantiles_are_confidence_intervals": False,
        "confidence_interval_implemented": False,
        "methods": methods,
        "limitations": [
            "The 22 outlets are nested within only two region-level assignment units.",
            "Outlet-level sign flips do not reproduce the treatment assignment mechanism.",
            "The Webb and Rademacher p-values are computational sensitivities, not reliable causal inference.",
            "HC2 adjusts restricted residuals for observation-level leverage; cluster-level CRV3 adjustment is not used.",
        ],
    }


def plot_trends(monthly: pd.DataFrame, frame: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    for treatment, label in ((0, "Comparison"), (1, "Treatment")):
        subset = monthly.loc[monthly["treatment_region"].eq(treatment)]
        ax.plot(subset["month"], subset["no_show_rate"] * 100, marker="o", markersize=3, label=label)
    intervention = pd.Timestamp("2025-01-01")
    ax.axvline(intervention, color="black", linestyle="--", linewidth=1.5, label="Intervention")
    ax.axvspan(monthly["month"].min(), intervention, alpha=0.08, color="gray", label="Pre-intervention")
    ax.set_title("Synthetic Outlet-Month No-Show Trends")
    ax.set_ylabel("Mean no-show rate (%)")
    ax.set_xlabel("Month")
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS / "19_did_no_show_trends.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 6))
    for treatment, label in ((0, "Comparison"), (1, "Treatment")):
        subset = monthly.loc[monthly["treatment_region"].eq(treatment)]
        ax.plot(subset["month"], subset["revenue_per_visit"], marker="o", markersize=3, label=label)
    ax.axvline(intervention, color="black", linestyle="--", linewidth=1.5, label="Intervention")
    ax.axvspan(monthly["month"].min(), intervention, alpha=0.08, color="gray", label="Pre-intervention")
    ax.set_title("Synthetic Outlet-Month Revenue per Visit Trends")
    ax.set_ylabel("Mean revenue per visit")
    ax.set_xlabel("Month")
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS / "20_did_revenue_trends.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_parallel_trends(monthly: pd.DataFrame) -> None:
    pre = monthly.loc[monthly["month"] < pd.Timestamp("2025-01-01")].copy()
    fig, ax = plt.subplots(figsize=(11, 6))
    for treatment, label in ((0, "Comparison"), (1, "Treatment")):
        subset = pre.loc[pre["treatment_region"].eq(treatment)]
        x = np.arange(len(subset))
        y = subset["no_show_rate"].values
        ax.plot(subset["month"], y * 100, marker="o", markersize=3, label=label)
        coef = np.polyfit(x, y, 1)
        ax.plot(subset["month"], (coef[0] * x + coef[1]) * 100, linestyle="--", linewidth=1.5)
    ax.set_title("Pre-Intervention Trends and Linear Fits")
    ax.set_ylabel("Mean no-show rate (%)")
    ax.set_xlabel("Month")
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS / "21_did_parallel_trends.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_event_study(event: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.axhline(0.0, color="black", linewidth=1)
    ax.axvline(-0.5, color="gray", linestyle="--", linewidth=1)
    ax.errorbar(
        event["relative_month"],
        event["coefficient"] * 100,
        yerr=[
            (event["coefficient"] - event["ci_95_low"]) * 100,
            (event["ci_95_high"] - event["coefficient"]) * 100,
        ],
        fmt="o",
        capsize=3,
    )
    ax.set_title("Synthetic No-Show Event Study")
    ax.set_xlabel("Months relative to January 2025 intervention")
    ax.set_ylabel("Treatment-minus-comparison difference (percentage points)")
    fig.tight_layout()
    fig.savefig(CHARTS / "22_did_event_study.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 4 synthetic Difference-in-Differences analysis")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    args = parser.parse_args()
    input_path = args.input if args.input.is_absolute() else ROOT / args.input
    if not input_path.exists():
        raise FileNotFoundError(
            f"Cleaned historical DiD input not found: {input_path}. "
            "The available processed panel is data/processed/historical_did_clean.csv."
        )

    REPORTS.mkdir(parents=True, exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)

    frame = pd.read_csv(input_path, parse_dates=["month"])
    required = {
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
    }
    missing_columns = sorted(required - set(frame.columns))
    if missing_columns:
        raise RuntimeError(f"Missing required columns: {missing_columns}")
    if set(frame["data_label"].dropna()) - {"SYNTHETIC"}:
        raise RuntimeError("The historical panel is not explicitly labelled SYNTHETIC")

    validation = validate_panel(frame)
    if validation["outlet_month_duplicates"] != 0:
        raise RuntimeError("Outlet-month duplicate observations found")
    if validation["invalid_no_show_rows"] != 0:
        raise RuntimeError("Invalid no-show count observations found")
    if validation["month_outlet_coverage_min"] != validation["outlet_count"]:
        raise RuntimeError("The panel is not balanced across every month")
    if validation["outlet_month_coverage_min"] != validation["month_count"]:
        raise RuntimeError("The panel is not balanced across every outlet")
    if not validation["region_treatment_assignment_consistent"]:
        raise RuntimeError("Treatment assignment varies within a region-level unit")

    monthly = monthly_group_averages(frame)
    monthly.to_csv(REPORTS / "did_monthly_group_averages.csv", index=False)

    no_show_basic, no_show_basic_model = basic_did(frame, "no_show_rate")
    no_show_weighted, no_show_weighted_model = basic_did(
        frame, "no_show_rate", "appointment_count"
    )
    revenue_basic, revenue_basic_model = basic_did(frame, "revenue_per_visit")
    parallel = parallel_trends(frame)
    event, event_summary = event_study(frame, "no_show_rate")
    event.to_csv(REPORTS / "did_event_study.csv", index=False)
    placebo = placebo_test(frame)
    leaveout = leave_one_out(frame)
    leaveout.to_csv(REPORTS / "did_leave_one_out.csv", index=False)
    wild_bootstrap = wild_cluster_bootstrap(frame, "no_show_rate")
    (REPORTS / "did_wild_cluster_bootstrap.json").write_text(
        json.dumps(wild_bootstrap, indent=2),
        encoding="utf-8",
    )

    plot_trends(monthly, frame)
    plot_parallel_trends(monthly)
    plot_event_study(event)

    pre_treatment = frame.loc[frame["post_intervention"].eq(0)]
    post_treatment = frame.loc[frame["post_intervention"].eq(1)]
    parallel_assessment = "Potentially credible only descriptively; formal pre-trend diagnostic does not prove parallel trends"
    parallel_p = parallel["unweighted"]["p_value_cluster_outlet"]
    if parallel_p < 0.10:
        parallel_assessment = "Failed or concerning: the pre-treatment differential trend is statistically distinguishable"

    results = {
        "synthetic_data": True,
        "input_file": str(input_path.relative_to(ROOT)).replace("\\", "/"),
        "validation": validation,
        "basic_did": {
            "no_show_rate_unweighted": no_show_basic,
            "no_show_rate_appointment_weighted": no_show_weighted,
            "revenue_per_visit": revenue_basic,
        },
        "parallel_trends": parallel,
        "parallel_trends_assessment": parallel_assessment,
        "event_study": event_summary,
        "placebo": placebo,
        "sensitivity": {
            "leave_one_out": leaveout.to_dict("records"),
            "wild_cluster_bootstrap": wild_bootstrap,
            "outlet_cluster_limit": (
                "The conventional covariance and wild bootstrap cluster by outlet, "
                "but treatment is assigned at region level. The 22 outlets are nested "
                "within one treated and one comparison region, so neither method "
                "provides reliable treatment-level causal inference."
            ),
        },
        "assumptions": {
            "intervention_month": "2025-01-01",
            "pre_period": "2023-01-01 through 2024-12-01",
            "post_period": "2025-01-01 through 2025-12-01",
            "treatment_definition": "treatment_region=1",
            "comparison_definition": "treatment_region=0",
            "outcome_primary": "no_show_rate",
            "inference": INFERENCE_DESCRIPTION,
            "synthetic_truth_not_used": True,
            "observed_only": True,
        },
        "causal_interpretation": (
            "Treatment is assigned at region level with only one treated and one comparison "
            "region. Reliable treatment-level causal inference is not identifiable from this "
            "design. The basic estimates are descriptive/associational; outlet clustering "
            "and wild bootstrap sensitivities do not fix the insufficient assignment-unit "
            "count or the concerning pre-treatment trend. These synthetic results are not "
            "evidence of real-world salon impact."
        ),
    }

    (REPORTS / "did_results.json").write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
