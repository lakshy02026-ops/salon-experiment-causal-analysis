# Phase 5 Exploratory CUPED Progress Report

**Synthetic-data notice:** The dataset and results in this report are synthetic
and are not evidence of actual salon business performance.

**Scope:** Limited customer-level booking-count adjustment for the primary no-show metric
**Status:** Implemented and revalidated

## Implementation

- Added an exploratory CUPED helper to `src/ab_test_analysis.py`.
- Covariate: count of 2024 appointment records with `booking_date < 2024-12-01`, aggregated by customer.
- Missing-history customers receive mean imputation of the observed booking count plus a missing-history indicator.
- January 2025 no-show outcomes are not used as baseline covariates.
- The CUPED coefficient is estimated by appointment-weighted least squares.
- Fixed coefficients are applied to 5,000 customer-clustered bootstrap draws using seed 20261119.
- Existing unadjusted no-show results remain unchanged and available.

## Results

- Eligible customers with history: 1,618 of 99,979 (1.618%).
- Control history coverage: 823 of 50,000 assigned control customers.
- Treatment history coverage: 795 of 50,000 assigned treatment customers.
- Unadjusted estimate: -2.469673 percentage points.
- Unadjusted 95% bootstrap CI: [-2.697185, -2.238347] percentage points.
- Exploratory CUPED estimate: -2.469607 percentage points.
- Exploratory CUPED 95% bootstrap CI: [-2.6969999, -2.2382004] percentage points.
- Appointment-outcome variance reduction: approximately 0.000080%.
- Bootstrap variance reduction: approximately 0.0131%.
- The CUPED CI was marginally narrower, but the difference was negligible.

## Conclusion

The sparse booking-count covariate provided no confirmed meaningful variance reduction. The exploratory result does not replace the original Phase 3B unadjusted primary analysis.
