# Phase 4 Difference-in-Differences Review Report

**Scope:** Synthetic historical outlet-month DiD analysis and wild-cluster bootstrap
**Verdict:** PASS WITH CONDITIONS — computation verified; causal inference not identifiable

## Files reviewed

- `src/did_analysis.py`
- `src/generate_synthetic_data.py` (historical assignment construction)
- `data/processed/historical_did_clean.csv`
- `reports/did_wild_cluster_bootstrap.json`
- `reports/did_results.json`
- `reports/did_monthly_group_averages.csv`
- `reports/did_event_study.csv`
- `reports/did_leave_one_out.csv`
- `reports/DID_ANALYSIS_REPORT.md`
- `reports/PHASE_4_PROGRESS_REPORT.md`

No raw or processed data was modified, and synthetic-truth metadata was not used.

## Treatment assignment review

Treatment assignment is at the **region-group level**. There are exactly **2 independent assignment units**: **1 treated region** containing 11 outlets and **1 comparison region** containing 11 outlets. The generator assigns treatment based on `region_group`; the cleaned panel confirms the same assignment for every outlet-month row.

The 22 outlets are not 22 independent treatment assignments. Outlet clustering can address serial dependence within an outlet but does not address shared region shocks, and it clusters below the actual assignment level. Region-level clustering would have only two clusters. Reliable treatment-level causal inference is not identifiable from this design.

## Validation checks

| Check | Result |
|---|---|
| 792 panel rows, 22 outlets × 36 months | PASS |
| Outlet-month uniqueness and complete balanced coverage | PASS |
| Missing values and invalid no-show counts | PASS - none |
| Region assignment constant within region | PASS |
| Assignment unit count | PASS - two regions, one per group |
| Analysis executed with project virtual environment | PASS |
| Bootstrap output embedded consistently in both JSON files | PASS |
| 9,999 valid draws per bootstrap method | PASS |
| Invalid/non-finite draws counted; valid-draw denominator used | PASS - 0 invalid per method |
| Deterministic method seeds recorded | PASS |
| Matrix HC1 bootstrap standard error matches conventional model | PASS |
| Null quantiles not labelled as effect confidence intervals | PASS |
| Raw/processed datasets unchanged | PASS |
| Synthetic-truth metadata excluded from observed analysis | PASS |

## Bootstrap methodology review

The restricted model omits the treatment-by-post term and includes outlet and month fixed effects. Under this restricted null, residuals are multiplied by one cluster weight per outlet and added to restricted fitted values. The unrestricted treatment-by-post coefficient is then refit and studentized with outlet-clustered HC1 covariance.

The implementation reports the original unadjusted Rademacher result plus two HC2-residual variants: Rademacher and Webb six-point. Each has 9,999 requested and valid draws, uses the plus-one p-value `(exceedances + 1)/(valid draws + 1)`, and reports zero exceedances (p=0.0001). Seeds are 20261130, 20261131, and 20261132. The matrix-form HC1 covariance used in bootstrap draws reproduces the standard error from the conventional outlet-clustered model.

No genuine bootstrap confidence interval is implemented. Coefficient percentiles are null-distribution ranges only. The HC2 variant uses observation-level leverage adjustment; cluster-level CRV3 adjustment is not used. More importantly, outlet-level sign flips do not match the region-level treatment assignment. All bootstrap p-values are computational sensitivity statistics, not reliable causal inference.

## Results and interpretation

The unweighted no-show coefficient is -0.014464 (-1.446 percentage points), with conventional outlet-clustered SE 0.002470, conventional 95% CI [-0.019304, -0.009623], and conventional p=4.72e-9. These are **conventional outlet-clustered results**, not wild-bootstrap results or reliable treatment-level causal estimates.

Wild-bootstrap null coefficient quantiles:

- Unadjusted Rademacher: [-0.007523, 0.007626]
- HC2 Rademacher: [-0.007863, 0.007989]
- HC2 Webb six-point: [-0.007827, 0.007929]

These are not confidence intervals. The observational DiD estimate remains descriptive/associational because there is one treated region and one comparison region. The pre-treatment differential trend is concerning (unweighted p=0.0556; appointment-weighted p=0.0515). Bootstrap methods cannot fix an invalid parallel-trends assumption or insufficient treatment-assignment units.

## Remaining limitations

- One treated and one comparison region prevent reliable treatment-level causal inference.
- Twenty-two outlet clusters do not resolve the two-unit assignment design; wild-bootstrap validity is not guaranteed here.
- Pre-trend evidence is concerning. A non-significant pre-trend test would not prove parallel trends.
- Only 36 months are observed, including 24 pre and 12 post.
- Synthetic data only; no real-world business impact is established.

## Final verdict

**PASS WITH CONDITIONS.** The bootstrap code, reproducibility, draw accounting, covariance calculation, and reporting labels were validated. The condition is fundamental: the bootstrap is sensitivity-only and the DiD contrasts must remain descriptive/associational. Reliable treatment-level causal inference requires a design with multiple independently assigned treated and comparison regions.
