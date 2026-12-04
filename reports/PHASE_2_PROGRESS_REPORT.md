# Phase 2 Progress Report — Synthetic Data Generation

**Project:** Salon Experiment & Causal Analysis — Coimbatore
**Scope:** Reproducible synthetic data generation, quality-issue injection,
validation, and documentation. No Phase 3 analysis was started.

## Summary

The workspace had no real CSV or Excel salon data. Created a reproducible,
clearly labelled synthetic dataset for development and testing using the
existing project virtual environment (Python 3.13.7, NumPy 2.5.4, pandas 3.1.1).
The generator seed is **20261115**.

| Output | Rows |
|---|---:|
| Appointments | 300,000 |
| Outlets | 22 |
| Stylists | 176 |
| Outlet-specific services | 176 |
| Product sales | 72,835 |
| Customer experiment assignments | 100,000 |
| Historical DiD outlet-month panel | 792 |

The historical panel is separate from the randomized A/B data. It covers 22
outlets for 36 months, with 24 pre-intervention and 12 post-intervention
periods.

## Files created

- `src/generate_synthetic_data.py` — deterministic table generation; overwrites
  named outputs instead of appending.
- `src/validate_synthetic_data.py` — schema, row count, key, integrity, quality
  issue, allocation, and reproducibility checks.
- `data/raw/appointments.csv`
- `data/raw/outlets.csv`
- `data/raw/stylists.csv`
- `data/raw/services.csv`
- `data/raw/product_sales.csv`
- `data/raw/experiment_assignments.csv`
- `data/raw/historical_did.csv`
- `data/metadata/synthetic_truth.json` — ground-truth simulation parameters
  and issue counts; not for experiment estimates.
- `reports/SYNTHETIC_DATA_DICTIONARY.md`
- `reports/SYNTHETIC_DATA_QUALITY_REPORT.md`
- `reports/PHASE_2_PROGRESS_REPORT.md`
- Updated `README.md` with generation, validation, and audit commands.

Phase 1 audit files and `reports/PHASE_1_PROGRESS_REPORT.md` were not modified.

## Design and assumptions

### Randomized A/B synthetic experiment

- Name: Smart Appointment Reminder System.
- Control: Normal appointment process.
- Treatment: WhatsApp appointment reminder with rescheduling option.
- Randomization unit: identified synthetic customer.
- Allocation: reproducible balanced 50:50 assignment (50,000 per group).
- One fixed assignment persists across each identified customer's appointments.
- Unidentified walk-in records are not assigned a customer-level group.
- Primary metric: no-show rate.
- Secondary metrics: repeat visit within the generated period and revenue per
  visit.
- Guardrails: cancellation rate, discount cost, and synthetic complaints/opt-outs.
- Programmed no-show probabilities are 12.0% control and 9.5% treatment. Other
  small programmed outcome differences are described in the data dictionary
  and truth metadata. These mechanisms are not observed or estimated effects.

### Historical DiD simulation

- The independent panel has 22 outlets (11 treatment-region, 11 comparison-
  region) from 2023-01 through 2025-12.
- Simulated intervention starts in 2025-01, yielding 24 pre and 12 post
  monthly periods.
- Monthly no-show counts are sampled binomially; the outcome is the resulting
  monthly no-show rate.
- A common time trend, common month-of-year component, and random outlet
  effects are included.
- A differential treatment-region pretrend is deliberately included
  (treatment trend 0.00060 vs. comparison trend 0.00015 per month in the
  programmed rate scale). A treatment-region post-intervention shift is also
  simulated.
- Parallel trends is not guaranteed. The panel is suitable for testing a
  diagnostic workflow, not for asserting that the assumption holds or
  estimating a real intervention effect.

## Injected quality problems

Percentages use 300,000 final appointment rows, including duplicated records.
Issues can overlap.

| Issue | Count | Percentage |
|---|---:|---:|
| Walk-in client IDs missing (and no experiment group) | 25,000 | 8.3333% |
| No-shows incorrectly marked as cancellations | 1,200 | 0.4000% |
| Haircut appointment names not canonical | 23,862 | 7.9540% |
| Stylist IDs missing | 3,000 | 1.0000% |
| Exact duplicate appointment rows | 300 | 0.1000% |
| Revenue missing | 1,500 | 0.5000% |
| Negative invalid revenue | 300 | 0.1000% |
| Invalid outlet IDs | 300 | 0.1000% |

No injected issue is corrected by generation. Details and validation scope are
in `reports/SYNTHETIC_DATA_QUALITY_REPORT.md`.

## Validation and commands

Executed successfully with the project's existing environment:

```powershell
.\venv\Scripts\python.exe -m py_compile .\src\generate_synthetic_data.py .\src\validate_synthetic_data.py
.\venv\Scripts\python.exe .\src\generate_synthetic_data.py
.\venv\Scripts\python.exe .\src\validate_synthetic_data.py
```

Result: **55/55 validation checks passed**, including a second generation in a
temporary directory and SHA-256 comparison of seven CSVs plus the truth JSON at
the fixed seed.

## Limitations and phase boundary

- This is synthetic data only and contains no real business sources or personal
  information. It must not be presented as real salon performance.
- The JSON truth file records programmed effects for reproducibility and must
  never be used to compute experiment estimates or claim observed results.
- The simple generator does not model all operational processes, seasonality,
  customer behavior, service capacity, or confounding that real salon data may
  exhibit.
- No experiment analysis, causal inference, DiD estimate, or business
  recommendation has been produced. Phase 2 stops here pending review.
