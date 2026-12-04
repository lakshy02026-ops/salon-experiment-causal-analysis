# Phase 3B Progress and Revalidation Report

**Scope:** Synthetic A/B experiment analysis
**Status:** Corrections implemented and outputs regenerated

## Corrections completed

- Primary no-show estimand is now explicitly appointment-weighted.
- Customer IDs are resampled with all eligible appointment rows.
- The 95% CI uses the 5,000-sample customer-clustered bootstrap.
- Welch and appointment chi-square test values are not presented as primary inferential results.
- Cancellation uses the same appointment-weighted customer-clustered method.
- Repeat Visit Rate is used instead of causal retention terminology.
- Revenue uses appointment-weighted mean per valid visit and a customer-clustered 95% CI.
- Missing, negative, zero, and positive revenue counts are reported.
- Segment estimates use the same appointment-weighted estimand.
- Segments remain exploratory and are not multiplicity-adjusted.
- Observation window is calendar year 2025, with the required end-exclusive bound.
- Power is labeled as a simplified cluster-aware approximation; the 2 pp effect is explicitly illustrative.

## Revalidated results

- Eligible appointments: 274,422
- Eligible customers: 99,979
- Control: 135,725 appointments / 49,991 customers
- Treatment: 138,697 appointments / 49,988 customers
- No-show difference: -2.4697 percentage points
- No-show 95% CI: [-2.6972, -2.2383]
- Cancellation difference: +0.3154 percentage points
- Cancellation 95% CI: [+0.1053, +0.5277]
- Revenue difference: +48.58 per valid visit
- Revenue 95% CI: [+39.43, +57.78]

## Outputs

Regenerated:

- `src/ab_test_analysis.py`
- `reports/ab_test_results.json`
- `reports/ab_test_segment_results.csv`
- `reports/ab_test_baseline_balance.csv`
- Charts 13-18
- `reports/AB_TEST_ANALYSIS_REPORT.md`

## Validation

- Script executed with 5,000 bootstrap samples.
- JSON validation flags confirm nonempty arms, window bounds, estimator consistency, and the fixed reproducible seed.
- Baseline and segment CSVs reconcile to the regenerated analysis.
- Synthetic-truth metadata was not read by the analysis script.
- No raw or processed dataset was modified.

## Unresolved limitations

- Definitive 100% power and 0.55 pp MDE-style claims are not used; the remaining power output is a clearly approximate cluster-aware result, not a definitive power analysis.
- Segment `underpowered` flags remain descriptive thresholds, not formal power decisions.
- Multiplicity-adjusted segment conclusions are not produced.
- Repeat appointment rate is descriptive, not causal retention.
- Revenue, no-show, and cancellation estimates describe fictional synthetic records.
- No DiD or CUPED analysis was added.

The notebook will be executed with nbconvert after the source is aligned to the corrected JSON structure.

## Final verification status

**Status:** Verified with conditions

- `src/ab_test_analysis.py` was rerun successfully with 5,000 bootstrap samples.
- Obsolete, unused customer Welch/ttest helper code was removed from the analysis source; no Welch or old primary-test inference remains.
- `notebooks/02_AB_Test_Analysis.ipynb` was executed with the project virtual environment and saved in-place with refreshed outputs.
- The notebook was reconciled to `reports/ab_test_results.json`, `reports/ab_test_segment_results.csv`, and `reports/ab_test_baseline_balance.csv`.
- Primary no-show and cancellation estimands remain appointment-weighted proportions, with customer-clustered bootstrap percentile 95% CIs.
- The notebook explicitly labels segment findings as exploratory and multiplicity-unadjusted.
- The power analysis is explicitly labelled approximate and uses an illustrative 2 pp effect.
- The +0.3154 percentage-point cancellation difference is explicitly identified as a guardrail concern, and the notebook/report do not make an unsupported GO recommendation.
- The 2025 observation window is bounded by `2025-01-01` inclusive and `2026-01-01` exclusive.
- No observed-analysis code read synthetic-truth metadata.
- Raw and processed datasets were not modified.
