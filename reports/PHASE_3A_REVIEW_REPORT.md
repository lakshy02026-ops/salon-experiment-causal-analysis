# Phase 3A Independent Review Report

**Project:** Salon Experiment & Causal Analysis - Coimbatore
**Review scope:** Independent audit of Phase 3A cleaning and descriptive EDA
**Review date:** 2026-11-19
**Overall status:** PASS

## 1. Executive Summary

Phase 3A has a valid cleaning foundation and no observed evidence of incorrect
experiment allocation or accidental appointment deletion beyond the 300 extra
exact duplicate occurrences.

The reported discrepancies are internally consistent:

- 23,862 raw noncanonical haircut appointment rows became 23,832 in the cleaned
  copy because 30 of those rows were extra exact duplicates and were removed.
- 25,452 cleaned cancelled rows form a conservative review population.
  This is not evidence that all 25,452 are mislabelled no-shows. The 1,200
  misclassified no-shows are a synthetic-generation ground-truth count,
  separate from observed cancellation labels.
- The 66 product-sales mismatches are outlet-relationship defects, not
  unlinked sales. They affect outlet-level sales attribution but not the
  validity or existence of the sales lines.
- The 300 duplicate extra occurrences were removed and are fully audited.
- Experiment assignment coverage reconciles to 100,000 identified customers,
  split 50,000 control and 50,000 treatment; 25,000 walk-in rows receive no
  assignment.

The two identified outlet-chart conditions have been corrected. Revenue by
outlet and experiment appointment coverage now use the 22 valid outlet IDs
only.

## 2. Files Inspected

| File or directory | Review use |
|---|---|
| `reports/PHASE_3A_PROGRESS_REPORT.md` | Phase 3A claimed findings |
| `reports/DATA_CLEANING_REPORT.md` | Cleaning decisions and limitations |
| `reports/EDA_REPORT.md` | Reported descriptive findings |
| `reports/PHASE_2_PROGRESS_REPORT.md` | Generated row counts and injected issue counts |
| `reports/SYNTHETIC_DATA_QUALITY_REPORT.md` | Phase 2 quality definitions |
| `src/clean_data.py` | Cleaning logic and output-writing behavior |
| `notebooks/01_Data_Cleaning_EDA.ipynb` | Executed chart code and outputs |
| `data/raw/appointments.csv` and the other raw CSVs | Actual source counts and values |
| `data/processed/*.csv` and `cleaning_summary.json` | Cleaned datasets and audit decisions |
| `data/metadata/synthetic_truth.json` | Used only to identify the 1,200 intentionally injected ground-truth no-show misclassification count |
| `reports/charts/01...12*.png` | Confirmed all 12 files exist |

Observed findings below were calculated from raw or cleaned CSV values. The
synthetic truth metadata was not used to calculate observed result counts,
rates, assignments, or revenue.

## 3. Data Cleaning Verification

### 3.1 Duplicate removal

**Status: PASS**

**Evidence:**

- Raw appointments: 300,000 rows.
- Cleaned appointments: 299,700 rows.
- Raw `DataFrame.duplicated(keep="first")` result: 300 extra occurrences.
- `data/processed/duplicate_appointment_audit.csv`: 300 rows, each labelled
  `extra exact occurrence`.
- Removing the 300 extras by exact whole-row duplicate detection leaves the
  299,700 cleaned rows.

**Explanation:** The cleaning script identifies duplicates in the raw
appointment frame, keeps the first exact occurrence, writes every extra
occurrence to the audit file, and filters the extra occurrences from the
analytical copy.

**Recommendation:** None. The audit population is complete and no data copy was
altered silently.

### 3.2 Missing client IDs

**Status: PASS**

**Evidence:**

- Cleaned missing `client_id`: 25,000.
- Cleaned `is_identified_customer=False`: 25,000.
- Cleaned `missing_client_id_flag=True`: 25,000.
- No missing ID was replaced with a fabricated identifier.

**Explanation:** Missing IDs remain missing and are separately flagged as
unidentified/walk-in rows.

**Recommendation:** Do not impute client IDs in Phase 3B.

### 3.3 Missing stylist IDs

**Status: PASS**

**Evidence:** Cleaned `stylist_id` is missing on 3,000 rows and
`missing_stylist_id_flag=True` on the same rows.

**Explanation:** Missing stylists are preserved for audit rather than inferred.

**Recommendation:** Exclude or separately flag these rows in stylist-level
analyses.

### 3.4 Invalid outlet IDs

**Status: PASS**

**Evidence:** 300 cleaned rows have `invalid_outlet_id_flag=True`. The invalid
ID values remain in `outlet_id`; no substitute outlet was assigned.

**Recommendation:** Exclude invalid outlet IDs from valid-outlet denominators
and outlet rankings, or show them explicitly as an unknown-outlet category.

### 3.5 Missing and negative revenue

**Status: PASS**

**Evidence:**

- Missing revenue: 1,500 rows.
- Negative revenue: 300 rows.
- Valid revenue: 297,900 rows.
- Missing, negative, and valid flags reconcile as:
  299,700 = 1,500 missing + 300 negative + 297,900 valid.
- A 0.0 revenue remains valid because it is not missing or negative.

**Explanation:** Missing and negative values are retained and excluded from
valid-revenue calculations rather than imputed or transformed.

**Recommendation:** Continue to use `valid_revenue_flag` explicitly in all
financial analyses and avoid raw sums that include negative values.

## 4. Discrepancy Investigation

### 4.1 23,862 versus 23,832 service-name rows

**Status: PASS**

**Evidence:**

- Raw appointment rows with a service name differing from the service catalog
  canonical name: 23,862.
- Cleaned appointment rows with `raw_service_name != service_name`: 23,832.
- The 300 extra exact duplicate rows include 30 rows whose raw service name is
  noncanonical.
- 23,862 - 30 = 23,832.

**Explanation:** The Phase 2 count is from the raw 300,000-row dataset. The
Phase 3A count is from the 299,700-row analytical copy after removal of the
300 extra exact occurrences. Duplicate selection for issue injection deliberately
avoided most other injected issues, but 30 extra duplicate occurrences were
noncanonical haircut rows.

**Recommendation:** Report the 23,832 count as cleaned-copy affected rows and
the 23,862 count as raw-copy affected rows. Do not represent these as
competing cleaning errors.

### 4.2 Cancellation review flags

**Status: PASS WITH INTERPRETATION LIMITATION**

**Evidence:**

- Raw observed cancelled status: 25,482 rows.
- Cleaned observed cancelled status: 25,452 rows.
- Cleaned `possible_mislabeled_no_show_flag=True`: 25,452 rows.
- The 30 removed duplicate extras include 30 cancelled rows.

**Explanation:** The flag is deliberately broad. Every cleaned row with
observed status `Cancelled` receives the review flag; no cancellation is
relabeled and no outcome is inferred.

The 1,200 count is a synthetic truth metadata count describing records injected
as no-shows but labelled `Cancelled`. It is not the expected size of the
observed review flag. The relationship is:

- Total review-flag population: 25,452 cleaned cancellations.
- Known intentionally misclassified subset documented in truth metadata:
  1,200 raw injection IDs.
- Subtracting or relabeling 1,200 records as observed no-shows would be
  synthetic truth leakage and is prohibited for observed analysis.

**Recommendation:** Call it a `possible_mislabeled_no_show_review` population;
do not call it confirmed misclassified no-shows. Do not use the truth ID list
for Phase 3B observed-outcome calculations.

### 4.3 66 product-sales outlet mismatches

**Status: PASS**

**Evidence:**

- Product-sales rows: 72,835.
- Unlinked sales rows: 0.
- Sales rows with a linked appointment but mismatched outlet:
  66.
- 63 unique linked appointments underlie the 66 mismatches.
- The mismatch is between the sales table's valid `SYN-OUT-*` outlet and an
  invalid appointment `outlet_id` such as `OUTLET-ERR-*`.
- Mismatched sales amount: 63,420.
- Total sales amount: 66,887,050.

**Explanation:** The cleaning script uses the cleaned appointment outlet lookup.
An invalid appointment outlet is preserved in its original invalid form, so the
sales row cannot match the appointment's invalid outlet to a valid reference
outlet. The mismatches are therefore relationship/audit flags, not missing
links or deleted sales.

**Recommendation:** No deletion or adjustment. For outlet-level product-sales
aggregation, exclude rows with `outlet_consistent_flag=False` or explicitly
report them as unknown outlet. The 66 rows do not affect a product-level
global sales total, but they can affect outlet attribution and outlet revenue
rankings.

### 4.4 Duplicate removal completeness

**Status: PASS**

**Evidence:**

- 300 extra exact occurrences written to the audit.
- Raw kept-first row count is 299,700.
- Raw kept-first data equals the cleaned copy row count.
- Only duplicate extras were removed; no issue flag in the cleaning logic
  removes or imputes an appointment.

**Recommendation:** None.

## 5. Experiment Assignment Verification

### 5.1 Identified customer population

**Status: PASS**

**Evidence:**

- Identified appointment rows: 274,700.
- Unique identified customer IDs: 100,000.
- Control assignments: 50,000.
- Treatment assignments: 50,000.
- Missing customer assignment after join: 0.
- Inconsistent observed-versus-assigned values: 0.
- Walk-in rows with an assigned group: 0.

**Explanation:** Assignment consistency was checked with
`is_identified_customer` as the population gate. Walk-ins have missing
`client_id`, so their `assigned_group` is missing and they are excluded from
the customer consistency and unique-customer calculations.

**Recommendation:** None. Preserve the 25,000 unidentified rows in appointment
descriptive data but exclude them from customer-level experiment denominators.

### 5.2 Allocation balance

**Status: PASS**

**Evidence:** The experiment-assignment table contains exactly 50,000 control
and 50,000 treatment customer IDs. The allocated ID set is unique and has no
missing group assignment.

**Recommendation:** Record that the 50:50 customer allocation does not imply a
50:50 count of appointments.

## 6. EDA Verification

All 12 chart PNG files exist under `reports/charts/`.

| Chart | Status | Verification |
|---|---|---|
| 1. Appointment volume by month | PASS | Groups cleaned appointments by appointment month. Denominator is all 299,700 cleaned rows. Monthly volume is calculated before plotting. |
| 2. Status distribution | PASS | Uses cleaned appointment-status counts: Completed 243,177; No-show 31,071; Cancelled 25,452. |
| 3. No-show/cancellation rates | PASS | Uses cleaned row shares: No-show 31,071 / 299,700 = 10.37%; Cancelled 25,452 / 299,700 = 8.49%. Percent of cleaned appointments is the correct denominator. |
| 4. Positive valid revenue distribution | PASS WITH CAVEAT | Uses 241,661 positive, missing-free, nonnegative revenue rows. Missing and negative values are excluded; zeros are also excluded because the chart filters `revenue > 0`. It remains appropriate only as a positive-revenue histogram. |
| 5. Revenue by outlet | PASS | Uses `valid_revenue_flag=True`, `invalid_outlet_id_flag=False`, and membership in the 22-ID valid outlet table. Chart denominator: 297,601 appointment rows. Excludes 299 invalid-outlet rows with valid revenue, 1,499 valid-outlet missing-revenue rows, and 300 valid-outlet negative-revenue rows. |
| 6. Service popularity | PASS | Counts standardized `service_name` values over all cleaned appointments; the canonical mapping changes display names but not row counts. |
| 7. Booking type | PASS | Counts booking types over all cleaned appointments. |
| 8. Identified vs walk-in | PASS | Uses 274,700 identified and 25,000 unidentified rows; this is an appointment-row denominator, not a unique-customer count. |
| 9. Stylist volume | PASS | Counts present stylist IDs and shows the top 30. Missing-stylist 3,000 rows are excluded by `dropna=True`; the chart should not be interpreted as complete stylist coverage. |
| 10. Product sales | PASS | Aggregates all 72,835 sales lines by product ID: row count, quantity, and sales amount. It is descriptive and does not reaggregate to appointment visits. |
| 11. Missing values | PASS | Counts missing fields in the cleaned appointment table. Current values: client 25,000; stylist 3,000; revenue 1,500; outlet 0; service 0; experiment group 25,000 (walk-ins). |
| 12. Experiment coverage by outlet | PASS | Uses identified, assigned appointment rows at valid outlets: 274,422 rows across 22 outlets. Excludes 25,000 walk-in appointments and 278 invalid-outlet assigned appointment rows. The chart is appointment coverage, not customer allocation. |

**EDA interpretation checks**

- Status labels and rates are observed values, not treatment effects.
- Revenue charts do not impute missing or negative values.
- The walk-in chart does not generate customers.
- Stylist and product charts are descriptive only.
- The experiment coverage chart does not calculate any A/B effect.

**Correction applied:** Chart 5 and Chart 12 now filter
`invalid_outlet_id_flag=False` and require membership in the valid outlet
table. Chart 12 also requires `is_identified_customer=True` and a nonmissing
`assigned_group`. Titles explicitly identify the 22 valid outlets.

## 7. Data Integrity and Raw File Preservation

### 7.1 Row and reference integrity

**Status: PASS**

| Dataset | Raw | Processed | Result |
|---|---:|---:|---|
| Appointments | 300,000 | 299,700 | 300 extra duplicates removed |
| Outlets | 22 | 22 | Retained |
| Stylists | 176 | 176 | Retained |
| Services | 176 | 176 | Retained |
| Product sales | 72,835 | 72,835 | Retained |
| Experiment assignments | 100,000 | 100,000 | Retained |
| Historical DiD | 792 | 792 | Retained |

No unlinked product-sales appointment IDs were found.

### 7.2 Raw file preservation

**Status: PASS**

**Evidence:**

- `src/clean_data.py` only calls `read_csv` on `data/raw/` and writes to
  `data/processed/` and the audit/decision outputs.
- The cleaning script contains no raw-file write operation.
- The seven raw CSV row counts and synthetic schemas remain consistent with the
  Phase 2 report.
- Current SHA-256 hashes were recorded during this audit for all seven raw CSV
  files. Because no pre-Phase-3 baseline hashes were supplied in this workspace,
  this proves current integrity against the inspected files but not a
  byte-for-byte historical baseline.

**Recommendation:** Preserve a SHA-256 manifest of raw files before future
phases if reproducible change evidence is required.

## 8. Risks Before Phase 3B

1. **Low - Unknown-outlet sensitivity:** Outlet charts have explicit valid-only
   denominators. Invalid-outlet records remain available for audit.
2. **Medium - Mislabelled-no-show ambiguity:** 25,452 cancellations are a review
   population, not confirmed no-shows. Synthetic truth metadata must remain
   excluded from observed analysis.
3. **Medium - Revenue denominators:** Missing revenue, negative revenue, zero
   revenue, and invalid outlet IDs are separate issues. They must not be
   silently merged.
4. **Low - Product-sales outlet mismatch:** 66 sales lines should be explicitly
   excluded from outlet-level product attribution until the relationship is
   resolved.
5. **Low - Stylist and service denominators:** Missing stylist IDs and
   standardized service names require flag-aware reporting.
6. **Phase boundary:** Do not start A/B testing, treatment-effect calculations,
   DiD, CUPED, or causal conclusions until the above chart/denominator issues
   are resolved and the final review decision is accepted.

## 9. Final Review Decision

**PASS**

Phase 3A cleaning and corrected EDA are suitable to proceed to the next
reviewed phase. The cleaning implementation preserved all nonduplicate records,
accounted for the 300 duplicate extras, preserved missing/invalid values,
established conservative cancellation review flags, and verified a balanced
100,000-customer assignment without observed inconsistencies.

Final chart corrections:

- Chart 5: PASS; 297,601 valid-revenue appointment rows across 22 valid
  outlets.
- Chart 12: PASS; 274,422 identified, assigned appointment rows across 22
  valid outlets. This is appointment coverage, not customer allocation.

No Phase 3B A/B testing, treatment-effect analysis, DiD, or CUPED was performed
or endorsed.
