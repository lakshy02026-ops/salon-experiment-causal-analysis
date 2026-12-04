# Phase 3B A/B Experiment Analysis Review

**Scope:** Verification of the completed synthetic A/B analysis
**Verdict:** PASS WITH CONDITIONS

## Files reviewed

- `src/ab_test_analysis.py`
- `reports/ab_test_results.json`
- `reports/ab_test_segment_results.csv`
- `reports/ab_test_baseline_balance.csv`
- `notebooks/02_AB_Test_Analysis.ipynb`
- `reports/PHASE_3B_PROGRESS_REPORT.md`
- `reports/AB_TEST_ANALYSIS_REPORT.md`
- Chart outputs 13-18 in `reports/charts/`

## Validation checks and results

| Check | Result |
|---|---|
| Project virtual environment used | PASS - Python 3.13.7 in `venv/` |
| Notebook execution and output refresh | PASS - executed in-place with nbconvert |
| JSON window and validation flags | PASS |
| JSON/CSV structural reconciliation | PASS - 27 baseline rows and 33 segment rows |
| Notebook output reconciliation | PASS - eligible populations, no-show estimate/CI, cancellation estimate, and revenue difference match JSON |
| Chart files present | PASS - charts 13-18 exist |
| Corrected estimands and terminology | PASS |
| No old Welch-test primary inference | PASS - Welch is not used as primary inference |
| No causal retention claim | PASS - repeat appointment rate is explicitly descriptive |
| Bounded 2025 observation window | PASS - `[2025-01-01, 2026-01-01)` |
| Synthetic-truth metadata excluded | PASS - observed analysis and notebook report `synthetic_truth_not_used=true` |
| Segment multiplicity disclosure | PASS |
| Power approximation disclosure | PASS |
| Cancellation guardrail and no-GO handling | PASS |

## Statistical methodology review

The primary no-show estimand is appointment-weighted: observed no-show appointments divided by all eligible appointments within each assigned arm. Customer IDs are resampled as clusters, retaining all of a sampled customer's eligible appointment rows. The 5,000-resample percentile 95% bootstrap CI is the primary inference; the reported appointment-level chi-square is not used as primary evidence.

Cancellation uses the same appointment-weighted estimand and customer-clustered bootstrap inference. The result is a treatment-minus-control cancellation difference of +0.3154 percentage points, with a 95% CI of [+0.1053, +0.5277]. This positive cancellation difference is adverse and is treated as a guardrail concern.

Revenue uses valid, nonnegative visits as the denominator, with missing and negative revenue excluded. Repeat appointment rate is explicitly a descriptive occurrence metric and is not presented as causal retention.

Baseline balance uses standardized mean differences descriptively. Segment estimates use the same estimand and customer-clustered inference, but are explicitly exploratory and not multiplicity-adjusted. Power uses a simplified normal approximation with an estimated ICC/design effect; the 2 pp effect is illustrative, and the result is approximate rather than definitive.

## Remaining limitations

- Synthetic fictional data only; results must not be interpreted as real-world salon performance.
- The customer-clustered bootstrap does not provide a formal multiplicity-adjusted family of segment conclusions.
- The power/MDE output is approximate, with no definitive planning claim.
- Repeat appointment rate remains a descriptive occurrence metric, not causal retention.
- Revenue exclusions and the sparse pre-randomization baseline period remain explicit limitations.
- The increased cancellation rate creates a guardrail concern that prevents an unsupported GO recommendation.

## Final verdict

**PASS WITH CONDITIONS.** The notebook and reports use the corrected estimands, customer-clustered primary inference, bounded 2025 window, and accurate synthetic-data terminology. The conditions are statistical and decisional: segment and power interpretations must remain non-definitive, no multiplicity-adjusted segment claim may be made, and the adverse cancellation guardrail prevents a GO recommendation based on this evidence.
