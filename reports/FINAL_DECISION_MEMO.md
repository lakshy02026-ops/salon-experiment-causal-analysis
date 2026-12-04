# Final Decision Memo: Phases 3B and 4

**Scope:** Synthetic-only experiment and historical panel analyses
**Decision status:** **NO-GO / DO NOT ROLL OUT**
**Prepared:** 2026-11-30

## Decision

Do not launch or scale the tested intervention based on this evidence. The
randomized A/B analysis shows a favorable no-show reduction but an adverse
cancellation guardrail. The historical DiD estimate is descriptive only: there
is one treated and one comparison region, and the pre-treatment trend evidence
is concerning. Neither result supports a real-world salon decision.

## Phase 3B: randomized A/B experiment

The primary estimand is appointment-weighted and uses customer-clustered
percentile bootstrap inference over 5,000 resamples:

| Outcome | Treatment-minus-control | 95% CI |
|---|---:|---:|
| No-show rate | -2.4697 percentage points | [-2.6972, -2.2383] |
| Cancellation rate | +0.3154 percentage points | [+0.1053, +0.5277] |
| Revenue per valid visit | +48.58 | [+39.43, +57.78] |

Baseline balance is acceptable descriptively. Segment estimates are exploratory,
appointment-weighted, customer-clustered, and not multiplicity-adjusted. Power
is approximate, and the 2 percentage-point scenario is illustrative rather than
definitive.

**Guardrail conclusion:** the cancellation increase is adverse and statistically
distinguishable from zero. It prevents a GO recommendation. The treatment
produced a favorable reduction in the no-show rate and an increase in revenue
per valid visit.

## Phase 4: historical DiD

The primary panel specification has outlet and month fixed effects with
treatment-by-post interaction. There are 792 outlet-month observations from 22
outlets and 36 months.

| Sensitivity | Estimate | Outlet-clustered 95% CI |
|---|---:|---:|
| No-show rate, unweighted | -1.4463 percentage points | [-1.9303, -0.9623] |
| No-show rate, appointment-weighted | -1.4140 percentage points | [-1.8947, -0.9333] |
| Revenue per visit | -33.84 | [-65.99, -1.69] |

The unweighted and weighted pre-treatment differential linear trends are
borderline concerning (p = 0.0556 and p = 0.0515). The placebo cutoff estimate
is +0.402 percentage points (p = 0.2025). Leave-one-out no-show estimates remain
between -1.548 and -1.355 percentage points.

### Wild-cluster bootstrap

The saved `did_wild_cluster_bootstrap.json` and `did_results.json` report three
fixed-seed wild-cluster bootstrap-t sensitivities under the restricted null,
with weights assigned at the outlet level:

| Sensitivity | Seed | Valid / requested draws | Invalid draws | Exceedances | Two-sided p-value | Null coefficient 95% range (pp) |
|---|---:|---:|---:|---:|---:|---:|
| Rademacher, unadjusted | 20261130 | 9,999 / 9,999 | 0 | 0 | 0.0001 | [-0.7523, +0.7626] |
| Rademacher, HC2 | 20261131 | 9,999 / 9,999 | 0 | 0 | 0.0001 | [-0.7863, +0.7989] |
| Webb six-point, HC2 | 20261132 | 9,999 / 9,999 | 0 | 0 | 0.0001 | [-0.7827, +0.7929] |

The observed coefficient is -1.4464 percentage points (outlet-clustered
standard error 0.2470 percentage points; observed t = -5.8568). The reported
p-value uses `(exceedances + 1) / (valid draws + 1)`. These outlet-level
bootstrap results are sensitivity calculations only: treatment was assigned
to regions, with one treated and one comparison region, so there are only two
independent assignment units. The outlet-level weights do not reproduce that
assignment mechanism and do not provide valid region-level causal inference.
The null-distribution ranges are not effect confidence intervals; no bootstrap
confidence interval was implemented. The p-values do not establish a causal
effect or override the concerning pre-treatment trend.

## Final evidence synthesis

1. **A/B result:** no-show improvement is strong; cancellation deterioration is
   an adverse guardrail.
2. **Historical result:** the no-show association is stable across weighting and
   leave-one-out checks.
3. **Causal limitations:** the differential pre-trend is borderline and the event
   study is not fully reassuring.
4. **Inference limitations:** the 22 outlets are nested within only two
   independent region-level assignment units. Outlet-level bootstrap
   sensitivities do not replace region-level inference.
5. **Data limitation:** every estimate is based on fictional synthetic data.

## Recommendation

**NO-GO.** Do not present any estimate as a real-world causal effect or make a
business GO/scale decision. Before reconsideration, require a broader
out-of-sample or controlled implementation that prespecifies:

- a cancellation guardrail threshold and stopping rule,
- a credible parallel-trends design or additional pre-period evidence,
- a larger outlet/customer sample or stronger few-cluster inference,
- multiplicity-adjusted segment decisions,
- a synthetic-truth-free production observed-analysis plan.

## Implemented outputs

- [DiD implementation](../src/did_analysis.py)
- [Phase 3B report](AB_TEST_ANALYSIS_REPORT.md)
- [Phase 4 progress](PHASE_4_PROGRESS_REPORT.md)
- [Phase 4 review](PHASE_4_REVIEW_REPORT.md)
- [Wild-cluster bootstrap JSON](did_wild_cluster_bootstrap.json)
- [Primary DiD JSON](did_results.json)
