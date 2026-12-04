# Phase 5 Exploratory CUPED Review

**Scope:** Independent review of the booking-count CUPED implementation
**Verdict:** PASS WITH CONDITIONS

## Verification

- Assignment date: `2024-12-01`, with identified customer as the randomization unit.
- Covariate construction uses only records with `booking_date < 2024-12-01`.
- January 2025 no-show outcomes are not used as baseline covariates.
- Missing-history values are imputed with the observed mean and supplemented with a missing indicator.
- Customer IDs remain the bootstrap resampling unit.
- All 2025 eligible appointments remain attached to each sampled customer.
- The fixed CUPED coefficient is appointment-weighted.
- The unadjusted and CUPED bootstraps use 5,000 draws and seed 20261119.
- Synthetic-truth metadata is not used.

## Numerical reconciliation

- Original unadjusted no-show estimate and customer-clustered CI remain unchanged.
- CUPED estimate: -2.469607 percentage points.
- CUPED 95% CI: [-2.6969999, -2.2382004] percentage points.
- Booking-count coefficient: -0.020077.
- Missing-history coefficient: 0.000498.
- Bootstrap variance reduction: approximately 0.013%.

## Conditions

- Phase 5 is exploratory only.
- It must not replace or be described as superior to the Phase 3B primary result.
- The covariate has 98.382% missingness among eligible customers.
- The observed improvement is negligible; no confirmed variance reduction is claimed.
