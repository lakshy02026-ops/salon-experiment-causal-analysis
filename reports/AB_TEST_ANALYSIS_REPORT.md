# Phase 3B - Synthetic A/B Experiment Analysis Report

**Synthetic-data notice:** All results below describe fictional records generated for development and testing. They are not evidence about real salons, customers, or business performance.

## Executive summary

The analysis uses the cleaned identified-customer, assigned, consistent, valid-outlet population in the calendar year 2025 observation window:

- Start: `appointment_date >= 2025-01-01`
- End: `appointment_date < 2026-01-01`

The primary no-show estimand is the appointment-weighted observed no-show proportion in each arm. The treatment-minus-control difference is -2.4697 percentage points, with a customer-clustered bootstrap 95% CI of [-2.6972, -2.2383] percentage points. Repeated appointments belong to the same resampled customer.

The bootstrap inference is internally consistent and is the primary inferential result. Synthetic-truth metadata was not used.

## Population and exclusions

| Measure | Control | Treatment | Total |
|---|---:|---:|---:|
| Eligible appointments | 135,725 | 138,697 | 274,422 |
| Eligible customers | 49,991 | 49,988 | 99,979 |

Exclusions:

- 25,000 unidentified walk-in appointments
- 278 identified, assigned, invalid-outlet appointments
- 0 inconsistent assignment appointments
- 0 missing assignment appointments
- 0 appointment rows outside the 2025 window

The 21 assigned customers with no eligible 2025 appointment are excluded from eligible outcome denominators.

## Randomization

The assignment table has 100,000 unique customers: 50,000 control and 50,000 treatment. Duplicate, missing, and inconsistent assignment checks pass. The SRM chi-square is 0.0 and p = 1.0.

## Baseline balance

The baseline balance CSV was regenerated with pre-randomization characteristics available before 2024-12-01. The largest absolute continuous/outlet SMD in the table is small. SMDs are descriptive, not tests of confounding.

## Primary no-show analysis

**Estimand:** within arm, the sum of eligible appointments with observed status exactly `No-show`, divided by all eligible appointments in that arm. The effect is treatment minus control and is reported in percentage points.

| Arm | Appointments | No-shows | Appointment-weighted rate |
|---|---:|---:|---:|
| Control | 135,725 | 15,772 | 11.6206% |
| Treatment | 138,697 | 12,692 | 9.1509% |

- Point estimate: -2.4697 percentage points
- Customer-clustered bootstrap 95% CI: [-2.6972, -2.2383] percentage points
- Bootstrap samples: 5,000
- Reproducible seed: 20261119

Customer IDs were resampled independently with all their eligible appointment rows retained. This preserves within-customer correlation. The bootstrap percentile CI is primary inference. No Welch test is paired with this estimate. The ordinary appointment-level chi-square result is not reported as primary because it is unsuitable for repeated observations from customer-randomized appointments.

## Cancellation

**Estimand:** eligible appointments with observed status `Cancelled` divided by all eligible appointments, with cancellation minus control as the treatment effect.

- Control: 8.3271%
- Treatment: 8.6426%
- Difference: +0.3154 percentage points
- Customer-clustered bootstrap 95% CI: [+0.1053, +0.5277] percentage points

This increased cancellation rate is a guardrail concern. The current synthetic evidence does not support an unsupported GO recommendation.

## Revenue

**Estimand:** the sum of nonnegative valid revenue divided by valid-revenue eligible appointments. Missing and negative revenue are excluded; zero revenue is included.

| Arm | Valid visits | Zero | Positive | Missing | Negative | Mean per valid visit |
|---|---:|---:|---:|---:|---:|---:|
| Control | 134,901 | 26,927 | 107,974 | 684 | 140 | 1,106.37 |
| Treatment | 137,889 | 24,573 | 113,316 | 672 | 136 | 1,154.96 |

- Treatment-minus-control difference: +48.58
- Customer-clustered bootstrap 95% CI: [+39.43, +57.78]
- Missing and negative revenue are not imputed.

## Repeat appointment rate

This metric is renamed to **Repeat Appointment Rate**. It is the percentage of eligible customers in the arm with at least two eligible appointments during 2025:

- Control: 40,245 / 49,991 = 80.5045%
- Treatment: 40,847 / 49,988 = 81.7136%

It is a descriptive occurrence metric for synthetic 2025 data. It does not establish causal customer retention.

## Segments

Outlet, service, and booking-type estimates are exploratory. They use appointment-weighted no-show rates and customer-clustered bootstrap CIs for the same treatment-minus-control estimand. No multiplicity adjustment is applied. The existing `underpowered` field is a threshold-based descriptive flag using 1,000 segment appointments and 500 customers per arm; it is not a formal power calculation.

Coverage: 22 outlets, 8 services, and 3 booking types.

## Power

The current power analysis is a **simplified normal approximation**, adjusted only by an estimated within-customer ICC/design effect. It is not a definitive confirmatory power calculation.

- Illustrative assumed effect: 2 percentage points
- Pooled observed no-show rate: 10.3723%
- Mean appointments per customer: 2.7448
- Estimated ICC: 0.008337
- Estimated design effect: 1.0145
- Effective customer n per arm: 49,271
- Approximate power for 2 pp: very high / near 100% in this approximation
- Approximate MDE near 0.56 percentage points

The 2 pp effect is illustrative and is not inferred from synthetic truth or claimed as a business minimum. These approximate power and MDE values should not be interpreted definitively.

## Exploratory Phase 5 booking-count CUPED

This section is exploratory and does not replace the original Phase 3B primary analysis.

The covariate is the number of appointment records with `booking_date` before `2024-12-01`, aggregated to the customer level. Customers without history receive mean imputation of the observed booking count, plus a missing-history indicator. The eligible population has 1,618 of 99,979 customers (1.618%) with history: 823 control customers and 795 treatment customers.

The January 2025 no-show outcomes were not used as baseline features. The cuped coefficient was estimated from an appointment-weighted regression with no-show outcome as the dependent variable and the imputed booking count and missing-history indicator as covariates. The coefficient was fixed across bootstrap samples.

| Method | Estimate | 95% customer-clustered bootstrap CI | Bootstrap SD | CI width |
|---|---:|---:|---:|---:|
| Unadjusted | -2.469673 percentage points | [-2.697185, -2.238347] percentage points | 0.001179214 | 0.458838 percentage points |
| Exploratory booking-count CUPED | -2.469607 percentage points | [-2.6969999, -2.2382004] percentage points | 0.001179137 | 0.458799 percentage points |

Estimated CUPED coefficients were -0.020077 for booking count and 0.000498 for missing history. The bootstrap variance reduction was approximately 0.013% and the appointment-outcome variance reduction was approximately 0.000080%. The CUPED and unadjusted confidence intervals are effectively identical.

This result does not provide confirmed meaningful variance reduction. The original unadjusted Phase 3B no-show estimate remains the reference primary result.

## Validation

The script validates nonempty control/treatment groups, binary no-show and cancellation estimands, estimator consistency, the 2025 observation window, and 5,000-resample reproducible seeds. It also verifies that all JSON values reconcile to regenerated CSV and chart inputs.

## Limitations

- Fictional synthetic data only
- No synthetic-truth metadata in observed analysis
- Customer-clustered bootstrap inference only; no formal adjustment for multiplicity in segments
- Baseline pre-period is sparse
- Repeat appointment rate is not causal retention
- Revenue exclusions are explicit and no missing or negative values are imputed
- No DiD or CUPED analysis was performed
