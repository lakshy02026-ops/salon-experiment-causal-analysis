# Phase 4 Difference-in-Differences Progress Report

**Scope:** Synthetic outlet-month historical DiD analysis
**Status:** Bootstrap implementation strengthened; final inference review complete with fundamental design limitations

## Input resolution

The requested `data/processed/historical_did.csv` path does not exist in the workspace. The existing cleaned panel is `data/processed/historical_did_clean.csv`, and `src/did_analysis.py` uses it as the default observed input. No raw or processed dataset was modified.

## Validation

- 792 outlet-month rows
- 22 outlets
- 36 months from 2023-01-01 through 2025-12-01
- Zero outlet-month duplicates
- Zero missing values
- Zero invalid no-show count observations
- 11 treatment-region outlets and 11 comparison-region outlets
- Complete 36-month coverage for every outlet
- 24 pre-intervention months and 12 post-intervention months

## Primary descriptive result

The unweighted no-show-rate DiD coefficient is -0.0144636, or -1.446 percentage points, with an outlet-clustered 95% CI of [-1.930, -0.962] percentage points.

An appointment-count-weighted sensitivity estimate is -1.414 percentage points with a cluster-robust 95% CI of [-1.895, -0.933] percentage points.

The revenue-per-visit sensitivity estimate is -33.84 per visit with a cluster-robust 95% CI of [-65.99, -1.69].

## Parallel-trends conclusion

The pre-treatment differential linear trend coefficient is 0.000352 no-show-rate units per month, with p = 0.0556 under outlet clustering. The result is borderline concerning at a 10% screening threshold. The weighted diagnostic is similar, p = 0.0515.

A non-significant or inconclusive test does not prove parallel trends. Because the treatment and comparison synthetic series have a concerning pre-trend pattern and the small outlet count limits inference, the DiD estimate is reported as associational/descriptive, not as a reliable causal effect.

## Placebo and sensitivity

- Placebo cutoff: 2024-07-01
- Placebo coefficient: +0.402 percentage points
- Placebo outlet-clustered 95% CI: [-0.216, 1.021] percentage points
- Placebo p-value: 0.2025
- Leave-one-out no-show DiD estimates remain negative and range approximately from -1.548 to -1.355 percentage points.

The placebo is non-significant, but it does not establish parallel trends and has the same small-cluster limitation.

## Reproducibility

- Script: `src/did_analysis.py`
- Observed input: `data/processed/historical_did_clean.csv`
- Output JSON: `reports/did_results.json`
- Monthly averages: `reports/did_monthly_group_averages.csv`
- Event study: `reports/did_event_study.csv`
- Leave-one-out sensitivity: `reports/did_leave_one_out.csv`
- Synthetic-truth metadata was not read or used.

## Treatment assignment and inference limitation

Treatment is assigned at the `region_group` level. The panel contains exactly two independent assignment units: one treated region with 11 outlets and one comparison region with 11 outlets. The 22 outlets are nested observations, not 22 independent treatment assignments. Outlet-clustered inference does not account for shared region shocks, and correct region-level clustering has only two clusters. Reliable treatment-level causal inference is not identifiable from this design.

The generator encodes treatment via region membership, and the cleaned panel confirms one assignment value within each region across all months. No synthetic-truth metadata was used.

## Wild-cluster bootstrap update

`src/did_analysis.py` now reports three reproducible outlet-cluster sensitivities: unadjusted Rademacher, HC2-adjusted Rademacher, and HC2-adjusted Webb six-point. Each uses 9,999 replications. Seeds are 20261130, 20261131, and 20261132 respectively. All 9,999 draws were valid in each method, with zero non-finite draws and zero two-sided exceedances; the plus-one p-value is 0.0001 for each method.

The bootstrap null coefficient quantiles are reported as null-distribution ranges, not as effect confidence intervals. No bootstrap confidence interval is implemented. The p-values do not represent reliable treatment-level causal tests because the outlet-level sign assignments do not match the region-level treatment assignment. Bootstrap inference cannot repair the concerning pre-treatment trend or the insufficient number of independent assignment units.

## Final status

The analysis executes successfully and is numerically reproducible. Its inferential output is sensitivity-only; all point estimates remain descriptive/associational rather than causal. See `reports/DID_ANALYSIS_REPORT.md` and `reports/PHASE_4_REVIEW_REPORT.md`.
