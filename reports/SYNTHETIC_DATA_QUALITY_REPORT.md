# Synthetic Data Quality Report

## Scope and interpretation

This report describes intentionally generated test-data defects. It is not a
quality assessment of real salon data. The denominator for percentages below
is the final `appointments.csv` row count, **300,000**, including the exact
duplicate rows. Overlapping issue counts are not additive. Data was not
silently corrected.

## Intentionally introduced appointment issues

| Issue | Count | Percent of 300,000 appointments | Design |
|---|---:|---:|---|
| Walk-ins with missing client ID | 25,000 | 8.3333% | Missing IDs only on walk-ins; group assignment is also missing |
| Simulated no-shows incorrectly labelled `Cancelled` | 1,200 | 0.4000% | True simulated no-show outcomes are left with the incorrect status |
| Haircut name differs from canonical `Haircut` in appointment rows | 23,862 | 7.9540% | Catalog labels include `Hair cut` and `Haircut Service`; no normalization applied |
| Missing stylist ID | 3,000 | 1.0000% | Randomly selected appointment records |
| Exact duplicate appointment records | 300 | 0.1000% | Exact rows copied from otherwise unaffected records |
| Missing revenue | 1,500 | 0.5000% | Randomly selected appointment records |
| Negative (invalid) revenue | 300 | 0.1000% | Revenue set to a negative value on otherwise completed visits |
| Invalid outlet ID | 300 | 0.1000% | Outlet ID replaced with a non-reference synthetic error value |

Each issue percentage is `count / 300,000 × 100`, rounded to four decimal
places for display. The exact counts and more precise percentages are also
stored in `data/metadata/synthetic_truth.json`. A duplicated record contributes
to the final denominator; copies are selected to avoid copying another
deliberately injected appointment issue.

Service-name inconsistency also exists in the reference catalog: for the
haircut category, 22 outlet service rows use three different display labels
(`Haircut`, `Hair cut`, `Haircut Service`). The 23,862 appointment count is the
realized number of appointment rows using a noncanonical haircut label.

The 1,200 mislabeled no-show IDs are recorded in the truth metadata to document
the injection. They remain `Cancelled` in the appointment data. The metadata
must not be used to replace status values or as a source of experiment
estimates.

## Other checks

- No real names, phone numbers, or personal information are generated.
- Every generated dataset includes a `SYNTHETIC` label.
- There are 100,000 identified customer assignments: 50,000 control and 50,000
  treatment. Walk-ins with missing client IDs are not assigned as identifiable
  customers.
- Stylist and service foreign keys are valid when present.
- Zero revenue on a non-completed appointment is allowed and is not counted as
  an invalid value; the deliberately invalid revenue values are negative.
- Product lines reference appointment IDs and use the original outlet
  assignment; intentionally invalid appointment outlet IDs are not propagated
  to sales lines.
- Historical DiD rows have valid outlet keys, but are a separate simulation
  from the A/B experiment.

## Validation results

The project validator completed **55/55 checks successfully** for the Phase 2
generation. Checks cover expected columns and row counts, synthetic labels,
unique reference and assignment keys, appointment duplicate counts,
referential integrity, the intentional missing/invalid values, assignment
consistency and 50:50 balance, unidentified walk-in handling, historical
pre/post coverage, and fixed-seed reproducibility.

Reproducibility check compares SHA-256 hashes for all seven generated CSV
outputs and `synthetic_truth.json` against a second generation in a temporary
directory at seed `20261115`.

Run validation from the project root:

```powershell
.\venv\Scripts\python.exe .\src\validate_synthetic_data.py
```

## Limitations

- Generated proportions and effects are programmer-defined and are not
  empirical estimates or realistic claims about Coimbatore salons.
- The appointment dataset is synthetic and has simplified scheduling, visit,
  status, and revenue mechanisms.
- A 50:50 allocation by customer does not imply a 50:50 appointment count.
- Some fields, especially `is_repeat_visit`, are simulated indicators and do
  not establish real retention behavior.
- No attempt was made to clean, impute, normalize, or resolve the injected data
  defects.
- The historical simulation deliberately introduces unequal pre-intervention
  trends; no DiD estimate or parallel-trends conclusion is reported.
