# Phase 3A Progress Report

**Project:** Salon Experiment & Causal Analysis - Coimbatore
**Scope:** Synthetic data cleaning and exploratory data analysis only.
**Status:** Complete; awaiting review.

## Completed work

- Inspected all requested README and report files.
- Inspected actual CSV schemas and sample records.
- Created `src/clean_data.py`.
- Created processed cleaned datasets under `data/processed/`.
- Created and executed `notebooks/01_Data_Cleaning_EDA.ipynb`.
- Created 12 chart PNG files under `reports/charts/`.
- Created the cleaning and EDA reports.

## Row counts

| Dataset | Original | Cleaned |
|---|---:|---:|
| Appointments | 300,000 | 299,700 |
| Outlets | 22 | 22 |
| Stylists | 176 | 176 |
| Services | 176 | 176 |
| Product sales | 72,835 | 72,835 |
| Experiment assignments | 100,000 | 100,000 |
| Historical DiD | 792 | 792 |

## Data-quality handling

- Removed 300 extra exact duplicate appointment occurrences.
- Preserved 25,000 missing client IDs and added identification flags.
- Preserved 3,000 missing stylist IDs.
- Preserved 300 invalid outlet IDs.
- Preserved 1,500 missing revenue values and 300 negative revenue values.
- Standardized 23,832 cleaned appointment rows to catalog canonical service
  names.
- Added a review flag to 25,452 cancelled rows without relabeling any row.
- Validated all 72,835 product-sales appointment links; 66 rows had an outlet
  mismatch.
- Verified assignment consistency for 299,700 cleaned appointments.

## Experiment readiness

| Readiness item | Synthetic finding |
|---|---:|
| Identified appointment rows | 274,700 |
| Unique identified customers | 100,000 |
| Assigned control customers | 50,000 |
| Assigned treatment customers | 50,000 |
| Missing group assignments | 0 |
| Inconsistent customer assignments | 0 |
| Mean appointments per identified customer | 2.747 |
| Minimum appointments per customer | 1 |
| Median appointments per customer | 3 |
| Maximum appointments per customer | 10 |

Coverage by outlet is included in the executed notebook and chart
`reports/charts/12_experiment_coverage_by_outlet.png`.

## Final outlet-chart corrections

- Chart 5 now uses valid revenue and valid outlet IDs only. It represents 22
  outlets and excludes 299 invalid-outlet rows with valid revenue, 1,499
  valid-outlet missing-revenue rows, and 300 valid-outlet negative-revenue
  rows.
- Chart 12 now uses appointment-level, identified-customer records with
  assignments at valid outlets only. Its denominator is 274,422 appointment
  rows at 22 valid outlets. It excludes 25,000 unidentified walk-in
  appointments and 278 invalid-outlet appointment rows.
- Chart 5 status: PASS. Chart 12 status: PASS.

## Validation

- Cleaning script compiled successfully.
- EDA notebook executed successfully with the project virtual environment.
- 12 chart files were generated.
- All 72,835 product-sales lines had an appointment; 66 had an outlet mismatch.
- No missing or inconsistent experiment assignments were found.
- No treatment-effect or causal estimate was calculated.

## Errors and limitations

- No runtime errors occurred during the cleaning script or notebook execution.
- The first attempt to generate the notebook failed because of a temporary
  `ROOT` shell-variable issue; it was corrected by using a dedicated Python
  notebook builder.
- Cancellation/no-show separation cannot be conclusively derived from observed
  fields alone. Cancelled rows are flagged as a review population only.
- Synthetic truth metadata was not used to calculate observed findings.
- Historical DiD, A/B testing, hypothesis testing, DiD, CUPED, and any success
  claim remain outside this phase.
