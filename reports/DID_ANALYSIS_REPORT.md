# Phase 4 Difference-in-Differences Analysis Report

**Data status:** Synthetic records only
**Interpretation:** Descriptive/associational estimates; reliable treatment-level causal inference is not identifiable from this assignment design.

## Treatment assignment design

The historical data generator assigns `treatment_region` from `region_group`, and the observed cleaned panel confirms that mapping throughout all 36 months. Treatment is assigned at the **region-group level**, not independently at the outlet level:

| Region group | Assignment | Independent assignment units | Outlets |
|---|---:|---:|---:|
| Treatment region | Treated | 1 | 11 |
| Comparison region | Comparison | 1 | 11 |
| **Total** |  | **2** | **22** |

Thus there is one treated region and one comparison region. The 22 outlets are nested within these two assignments; they are not 22 independent treatment assignments. Outlet clustering can account for serial dependence within an outlet, but it does not account for shared region-level shocks across outlets and is below the treatment-assignment level. Clustering at the correct region level would provide only two clusters and cannot support reliable conventional cluster inference. Consequently, reliable treatment-level causal inference is not identifiable from this design.

The panel has 792 outlet-month rows, 22 outlets, and 36 months (January 2023 through December 2025), with 24 pre-intervention and 12 post-intervention months. It has no outlet-month duplicates, missing values, or invalid no-show counts.

## Conventional outlet-clustered estimates

The primary regression specification is:

`no_show_rate ~ outlet fixed effects + month fixed effects + treatment_region × post_intervention`

The reported regression covariance is conventional outlet-clustered HC1. These estimates are **descriptive/associational only**; outlet clustering does not repair the lack of independent treatment assignments.

| Estimate | Coefficient | Outlet-clustered SE | Conventional outlet-clustered 95% CI | Conventional p-value |
|---|---:|---:|---:|---:|
| No-show rate, unweighted | -0.014464 (-1.446 pp) | 0.002470 | [-0.019304, -0.009623] (-1.930 to -0.962 pp) | 4.72e-9 |
| No-show rate, appointment-weighted sensitivity | -0.014140 (-1.414 pp) | 0.002453 | [-0.018947, -0.009333] | 8.14e-9 |
| Revenue per visit | -33.84 | 16.40 | [-65.99, -1.69] | 0.0391 |

These intervals and p-values are conventional **outlet-clustered** results, not wild-bootstrap results and not reliable treatment-level causal inference.

The pre-treatment differential linear-trend estimate is 0.000352 no-show-rate units per month (outlet-clustered p=0.0556); the appointment-weighted diagnostic p-value is 0.0515. This is concerning, and a non-significant diagnostic would not establish parallel trends. The DiD coefficient must not be interpreted causally.

## Wild-cluster bootstrap review

The restricted bootstrap-generating model imposes the no-effect null by omitting the treatment-by-post term:

`no_show_rate ~ outlet fixed effects + month fixed effects`

Residuals are drawn from this restricted fit. For the leverage-adjusted variants, observation-level HC2 residuals are `e_i / sqrt(1 - h_ii)`. One weight is assigned per outlet and shared over that outlet's monthly rows:

- Rademacher: equally likely -1 and +1.
- Webb six-point: equally likely `-sqrt(1.5)`, -1, `-sqrt(0.5)`, `sqrt(0.5)`, +1, and `sqrt(1.5)`.

Each bootstrap outcome is the restricted fitted value plus its sign/weight-adjusted restricted residual. The bootstrap-t statistic refits the unrestricted DiD coefficient and studentizes it with outlet-clustered HC1 covariance. The implementation verifies that its matrix-form HC1 calculation reproduces the observed model's standard error.

There are 9,999 requested and valid draws per method; seed 20261130 is used for unadjusted Rademacher, with 20261131 and 20261132 for HC2 Rademacher and Webb. No draw was non-finite. The two-sided p-value uses `(exceedances + 1) / (valid draws + 1)`; each method had zero exceedances and reports 0.0001, the finite simulation resolution.

| Null sensitivity | HC2 residual adjustment | Valid / requested draws | Exceedances | Two-sided wild-bootstrap p | 2.5%-97.5% null coefficient quantiles |
|---|---|---:|---:|---:|---:|
| Rademacher | No | 9,999 / 9,999 | 0 | 0.0001 | [-0.007523, 0.007626] |
| Rademacher | Yes, observation-level HC2 | 9,999 / 9,999 | 0 | 0.0001 | [-0.007863, 0.007989] |
| Webb six-point | Yes, observation-level HC2 | 9,999 / 9,999 | 0 | 0.0001 | [-0.007827, 0.007929] |

The displayed coefficient quantiles are **null-distribution ranges**, not confidence intervals for the treatment effect. No genuine bootstrap confidence interval is implemented. These outlet-level bootstrap p-values are computational sensitivities only: outlet-level sign assignments do not reproduce the region-level treatment assignment, so the p-values must not be treated as valid causal tests.

HC2 is an observation-level residual leverage adjustment. Cluster-level CRV3 adjustment is not used; the restricted model includes outlet fixed effects and the outlet-cluster leverage blocks are singular, so a cluster-level leave-out correction is not supplied as if it were valid.

## Other checks and limitations

- Placebo cutoff: July 2024; estimate +0.402 pp, conventional outlet-clustered p=0.2025. This does not demonstrate parallel trends.
- Leave-one-out outlet estimates remain negative, but removing outlets does not increase the number of independent assignment regions.
- The parallel-trends evidence is concerning. Neither wild bootstrap method fixes a failed parallel-trends assumption.
- A larger number of independently assigned regions, preferably with multiple treated and comparison regions, is needed for treatment-level inference.
- All data and estimates are synthetic; no real-world business impact is established.
- Synthetic-truth metadata was not used for observed analysis.

## Conclusion

The corrected bootstrap implementation is reproducible and reports its null sensitivities, finite-draw counts, and p-value calculation transparently. However, the design has only one treated and one comparison region. Its outlet-clustered and wild-bootstrap inference cannot support reliable causal conclusions. Report the estimated contrasts as descriptive/associational only.
