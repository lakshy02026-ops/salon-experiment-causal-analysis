# Exploratory Data Analysis Report

**Synthetic-data finding notice:** All results below are synthetic-data findings
from fictional generated records, not real Coimbatore salon performance.

## Scope

The executed notebook is `notebooks/01_Data_Cleaning_EDA.ipynb`. It uses the
299,700-row cleaned appointments copy and 72,835-row cleaned product-sales copy.

## Descriptive findings

- Cleaned synthetic appointment status: 243,177 completed, 31,071 no-show
  labels, and 25,452 cancelled labels.
- Observed no-show label rate: 10.37%.
- Observed cancellation label rate: 8.49%.
- Missing client ID: 25,000 appointment rows.
- Missing stylist ID: 3,000 appointment rows.
- Missing revenue: 1,500; negative revenue: 300; invalid outlet ID: 300.
- The noncanonical haircut display name was standardized for 23,832 cleaned
  appointment rows using its synthetic catalog mapping.
- No unlinked product-sales rows were found. Sixty-six sales rows had an
  appointment-outlet mismatch.

## Chart outputs

All charts use meaningful titles, labelled axes, and a notebook interpretation.

| Chart | File |
|---|---|
| Appointment volume over time | `reports/charts/01_appointment_volume_over_time.png` |
| Appointment status distribution | `reports/charts/02_appointment_status_distribution.png` |
| No-show and cancellation rates | `reports/charts/03_no_show_cancellation_rates.png` |
| Revenue distribution | `reports/charts/04_revenue_distribution.png` |
| Revenue by outlet | `reports/charts/05_revenue_by_outlet.png` |
| Service popularity | `reports/charts/06_service_popularity.png` |
| Booking type distribution | `reports/charts/07_booking_type_distribution.png` |
| Walk-in vs identified customer | `reports/charts/08_walkin_vs_identified.png` |
| Stylist-level appointment volume | `reports/charts/09_stylist_volume.png` |
| Product-sales analysis | `reports/charts/10_product_sales.png` |
| Missing-value analysis | `reports/charts/11_missing_values.png` |
| Experiment coverage by outlet | `reports/charts/12_experiment_coverage_by_outlet.png` |

## Revenue and relationship limitations

Revenue charts exclude missing and negative values through explicit validity
flags. Zero revenue on non-completed visits is not treated as an imputation
issue. Product sales are a synthetic 72,835-line dataset and are not
re-aggregated to visit totals in this phase.

## Corrected outlet charts

### Chart 5: Revenue by outlet

**Final status: PASS**

The chart uses only the 22 valid outlet IDs from `outlets_clean.csv`, and
requires both `valid_revenue_flag=True` and
`invalid_outlet_id_flag=False`.

- Chart denominator: 297,601 cleaned appointment rows.
- Excluded invalid-outlet rows with valid revenue: 299.
- Excluded valid-outlet rows with missing revenue: 1,499.
- Excluded valid-outlet rows with negative revenue: 300.
- Valid outlets represented: 22.

Missing and negative revenue remain excluded. One invalid-outlet row is also
missing revenue and is excluded by the invalid-outlet and missing-revenue
rules.

### Chart 12: Experiment coverage by outlet

**Final status: PASS**

The chart uses appointment-level assignment-bearing records for identified
customers at valid outlets:

- `is_identified_customer=True`
- `assigned_group` is nonmissing
- `invalid_outlet_id_flag=False`
- `outlet_id` belongs to the 22 valid outlet IDs

- Chart appointment denominator: 274,422 rows.
- Excluded 25,000 unidentified walk-in appointment rows.
- Excluded 278 identified, assigned appointment rows with invalid outlet IDs.
- Valid outlets represented: 22.

The chart is appointment coverage, not customer allocation. It does not calculate
a treatment effect or imply experiment success.

## Interpretations

The notebook distinguishes observed status labels from an unresolved
mislabelled-no-show review population. It reports identified versus
unidentified appointments without converting missing client IDs into customer
counts. Revenue totals use valid values only. Stylist and product charts are
descriptive and do not imply causality or operational rankings outside the
synthetic dataset.

## Boundary

This report stops at descriptive exploration and experiment-readiness checks.
No A/B treatment effect, DiD estimate, hypothesis test, or CUPED analysis was
performed.
