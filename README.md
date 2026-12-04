# Salon Experiment & Causal Analysis

## Overview

This project develops a synthetic, reproducible workflow for evaluating a
fictional salon appointment-reminder intervention. It covers workspace
auditing, synthetic data generation, cleaning, exploratory analysis,
randomized A/B experiment estimation, Difference-in-Differences (DiD)
analysis, and a small exploratory CUPED sensitivity.

The project is designed to demonstrate statistical-analysis and
reproducibility practices in a portfolio or academic setting. It does **not**
provide evidence about any real salon, customer, outlet, or geographic market.

## Important Synthetic-Data Notice

**All datasets, estimates, charts, and findings in this project are
synthetic.** The source records were generated for development, testing,
methodology review, and demonstration purposes.

No estimate should be interpreted as real-world salon performance or real
customer behavior. The final recommendation is a methodological decision
based on the synthetic analysis, not a business instruction for an operating
company.

## Problem Statement

The fictional study considers a reminder intervention for salon appointments.
The study asks:

- Does the reminder change the no-show rate?
- Does it affect appointment cancellations?
- Does it affect revenue per valid visit?
- How stable are these estimates across segments?
- What can be learned from a separate regional historical panel?
- Does a limited historical booking-count covariate improve precision?

The project emphasizes transparent population definitions, uncertainty,
guardrails, synthetic-data safeguards, and the distinction between observed
association and reliable causal inference.

## Project Objectives

1. Document the initial workspace and available data.
2. Generate reproducible synthetic data with intentional quality issues.
3. Clean and audit the synthetic records without silently correcting ambiguity.
4. Estimate an appointment-weighted A/B no-show effect with customer-clustered
   uncertainty.
5. Assess cancellation and revenue guardrails.
6. Examine exploratory segment patterns without making multiplicity-adjusted
   segment claims.
7. Analyze a historical outlet-month panel while clearly separating descriptive
   estimates from treatment-level causal evidence.
8. Test whether a sparse booking-count covariate provides meaningful CUPED
   variance reduction.
9. Publish a reproducible, clearly qualified analysis package.

## Methodology and Workflow

### Phase 1 — Workspace Audit

Phase 1 inspected the workspace and established project setup, data-audit
utilities, requirements, and reporting conventions. The initial workspace had
no supported source CSV or Excel data.

The historical outputs
[reports/dataset_inventory.csv](reports/dataset_inventory.csv) and
[reports/data_audit_public.json](reports/data_audit_public.json) describe that **initial
empty workspace**: the audit found zero supported raw files and zero tables.
They are historical Phase 1 records, not an inventory of the final synthetic
dataset. The original local `reports/data_audit.json` is preserved but ignored
by Git because it contains machine-specific path metadata; use the public copy
for publication.

### Phase 2 — Synthetic Data Generation

Phase 2 introduced reproducible fictional data for development and testing.
The fixed generation seed is `20261115`.

The generated tables include:

- Appointments
- Outlets
- Stylists
- Services
- Product sales
- Customer-level randomized experiment assignments
- A separate historical outlet-month DiD panel

The synthetic truth file
[data/metadata/synthetic_truth.json](data/metadata/synthetic_truth.json)
documents generation mechanisms and intentionally injected quality issues.

**Synthetic truth metadata must never be used to calculate observed
experiment outcomes or to claim that an observed estimate equals a hidden
effect.** The A/B and DiD observed-analysis scripts do not use it.

### Phase 3A — Data Cleaning and EDA

The cleaning workflow preserves missing, invalid, negative, and unidentified
values unless a documented duplicate rule applies.

Key cleaning decisions include:

- Removing 300 extra exact duplicate appointment occurrences
- Preserving missing and invalid identifiers
- Preserving missing and negative revenue
- Adding explicit audit flags rather than silently recoding ambiguous outcomes
- Standardizing service display names without changing appointment counts
- Retaining a conservative cancellation review population

Phase 3A produced cleaned processed datasets, 12 descriptive charts, and
executed EDA notebook output.

### Phase 3B — A/B Experiment Analysis

The customer-randomized synthetic A/B population uses:

- Identified customers
- Assigned control or treatment status
- Valid outlets
- Calendar year 2025, from `2025-01-01` inclusive to `2026-01-01` exclusive

The primary no-show estimand is appointment-weighted:

```text
No-show appointments in arm / all eligible appointments in arm
```

The customer identifier is the bootstrap resampling cluster. Customer IDs are
resampled with all of their eligible appointments retained. The primary
uncertainty estimate uses 5,000 resamples with seed `20261119`.

Segment estimates are exploratory and are not multiplicity-adjusted.

### Phase 4 — Difference-in-Differences

The historical panel contains 792 outlet-month rows from 22 outlets and
36 months.

Treatment was assigned at the `region_group` level:

- 1 treated region containing 11 outlets
- 1 comparison region containing 11 outlets
- 2 independent treatment-assignment units total

The 22 outlets are nested observations within those two regions. They are not
22 independent treatment assignments. Outlet clustering accounts for some
dependence within outlets, but it does not replace treatment-level assignment
inference. Region-level clustering would involve only two clusters.

The Phase 4 sensitivity work includes outlet-clustered regression, pre-trend
checks, event-study estimates, placebo checks, leave-one-out estimates, and
wild-cluster-bootstrap sensitivities. These bootstrap calculations cannot
reproduce the regional assignment mechanism and remain sensitivity-only.

### Phase 5 — Exploratory CUPED Analysis

The exploratory CUPED covariate is the count of a customer's appointment
records with `booking_date` before `2024-12-01`. Missing historical coverage
is represented with mean imputation and a missing-history indicator.

This adjustment does not replace the Phase 3B unadjusted primary no-show
analysis. January 2025 outcomes are not used as baseline covariates.

## Technology Stack

- Python 3
- pandas
- NumPy
- SciPy
- Statsmodels
- scikit-learn
- Matplotlib
- Seaborn
- Jupyter and nbformat
- openpyxl

All dependencies are declared in
[requirements.txt](requirements.txt).

## Environment Setup

The project virtual environment is named `venv/` in the workspace.

Windows PowerShell setup using the existing environment:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

For a fresh environment:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Project Structure

```text
.
|-- README.md
|-- requirements.txt
|-- .gitignore
|-- data/
|   |-- metadata/
|   |   `-- synthetic_truth.json
|   |-- raw/
|   |   |-- appointments.csv
|   |   |-- experiment_assignments.csv
|   |   |-- historical_did.csv
|   |   |-- outlets.csv
|   |   |-- product_sales.csv
|   |   |-- services.csv
|   |   `-- stylists.csv
|   `-- processed/
|       |-- appointments_clean.csv
|       |-- cleaning_decisions.csv
|       |-- cleaning_summary.json
|       |-- duplicate_appointment_audit.csv
|       |-- experiment_assignments_clean.csv
|       |-- historical_did_clean.csv
|       |-- outlets_clean.csv
|       |-- product_sales_clean.csv
|       |-- services_clean.csv
|       `-- stylists_clean.csv
|-- notebooks/
|   |-- 01_Data_Cleaning_EDA.ipynb
|   |-- 02_AB_Test_Analysis.ipynb
|   `-- 03_DiD_Analysis.ipynb
|-- reports/
|   |-- AB_TEST_ANALYSIS_REPORT.md
|   |-- DATA_CLEANING_REPORT.md
|   |-- DID_ANALYSIS_REPORT.md
|   |-- EDA_REPORT.md
|   |-- FINAL_DECISION_MEMO.md
|   |-- PHASE_1_PROGRESS_REPORT.md
|   |-- PHASE_2_PROGRESS_REPORT.md
|   |-- PHASE_3A_PROGRESS_REPORT.md
|   |-- PHASE_3A_REVIEW_REPORT.md
|   |-- PHASE_3B_PROGRESS_REPORT.md
|   |-- PHASE_3B_REVIEW_REPORT.md
|   |-- PHASE_4_PROGRESS_REPORT.md
|   |-- PHASE_4_REVIEW_REPORT.md
|   |-- PHASE_4_FINAL_INDEPENDENT_AUDIT.md
|   |-- PHASE_5_PROGRESS_REPORT.md
|   |-- PHASE_5_REVIEW_REPORT.md
|   |-- SYNTHETIC_DATA_DICTIONARY.md
|   |-- SYNTHETIC_DATA_QUALITY_REPORT.md
|   |-- ab_test_results.json
|   |-- ab_test_baseline_balance.csv
|   |-- ab_test_segment_results.csv
|   |-- did_results.json
|   |-- did_wild_cluster_bootstrap.json
|   |-- did_monthly_group_averages.csv
|   |-- did_event_study.csv
|   |-- did_leave_one_out.csv
|   |-- data_audit_public.json
|   |-- dataset_inventory.csv
|   `-- charts/
|-- src/
|   |-- data_audit.py
|   |-- generate_synthetic_data.py
|   |-- validate_synthetic_data.py
|   |-- clean_data.py
|   |-- build_eda_notebook.py
|   |-- ab_test_analysis.py
|   `-- did_analysis.py
`-- venv/
```

The virtual environment is an existing local development environment and is
excluded by `.gitignore`.

## Regenerate Synthetic Data and Validate

From the project root:

```powershell
.\venv\Scripts\python.exe .\src\generate_synthetic_data.py
.\venv\Scripts\python.exe .\src\validate_synthetic_data.py
```

The generator has a fixed default seed of `20261115`. The validation script
checks schemas, row counts, keys, allocation, quality issues, and
deterministic reproducibility.

The generator overwrites its named outputs. The validator verifies the fixed
seed and project outputs; it also compares a temporary second generation
without changing the project data.

Do not use
[data/metadata/synthetic_truth.json](data/metadata/synthetic_truth.json) to
calculate or infer observed effects.

## Run the Workspace Audit

The historical read-only audit utility can be run with:

```powershell
.\venv\Scripts\python.exe .\src\data_audit.py
```

This utility inventories supported CSV, XLSX, and XLSM files under `data/raw/`
and writes `reports/dataset_inventory.csv` and the privacy-safe
`reports/data_audit_public.json`. The audit stores a project-relative data
directory, or a neutral placeholder for data outside the project. It does not
overwrite the preserved local `reports/data_audit.json`. It does overwrite the
two generated report files above; running it now replaces the historical
empty-workspace inventory with a current audit of the synthetic raw data. This
is not the synthetic-dataset validation workflow.

## Run the Cleaning and EDA Workflow

```powershell
.\venv\Scripts\python.exe .\src\clean_data.py
.\venv\Scripts\python.exe .\src\build_eda_notebook.py
```

The cleaning script writes cleaned and audit outputs under `data/processed/`
and EDA outputs under `reports/`.

The executed notebook is
[notebooks/01_Data_Cleaning_EDA.ipynb](notebooks/01_Data_Cleaning_EDA.ipynb).

## Run the A/B Analysis

```powershell
.\venv\Scripts\python.exe .\src\ab_test_analysis.py --bootstrap-samples 5000
```

The source rewrites the A/B reports and charts for 5,000 bootstrap draws.

The existing analysis notebook is
[notebooks/02_AB_Test_Analysis.ipynb](notebooks/02_AB_Test_Analysis.ipynb).
The notebook loads and reconciles the existing A/B JSON and CSV outputs.

## Run the DiD Analysis

```powershell
.\venv\Scripts\python.exe .\src\did_analysis.py
```

This uses `data/processed/historical_did_clean.csv` and produces the DiD
JSON and CSV sensitivity outputs under `reports/`.

The existing notebook is
[notebooks/03_DiD_Analysis.ipynb](notebooks/03_DiD_Analysis.ipynb).

## Notebook Execution

The notebooks contain saved executed outputs. For a new environment, open
Jupyter in the project root:

```powershell
.\venv\Scripts\python.exe -m jupyter lab
```

Then open:

- [notebooks/01_Data_Cleaning_EDA.ipynb](notebooks/01_Data_Cleaning_EDA.ipynb)
- [notebooks/02_AB_Test_Analysis.ipynb](notebooks/02_AB_Test_Analysis.ipynb)
- [notebooks/03_DiD_Analysis.ipynb](notebooks/03_DiD_Analysis.ipynb)

If a notebook is re-executed, outputs may be rewritten. Use a clean review
process and preserve the reviewed reports and result versions.

## Key Synthetic A/B Findings

These figures summarize fictional records only.

| Outcome | Synthetic treatment-minus-control result |
|---|---:|
| No-show rate | Approximately **-2.47 percentage points** |
| Cancellation rate | Approximately **+0.315 percentage points** |
| Revenue per valid visit | Approximately **+48.58** |

The no-show customer-clustered bootstrap 95% confidence interval is
approximately `[-2.6972, -2.2383]` percentage points.

The cancellation difference is approximately
`[+0.1053, +0.5277]` percentage points and is treated as an adverse guardrail.

The revenue-per-valid-visit difference is approximately
`[+39.43, +57.78]`, with missing and negative revenue explicitly excluded.

The no-show estimate is strong in the fictional A/B population, but the
synthetic cancellation increase prevents an unsupported GO recommendation.

## Repeat Appointment Rate

The project also reports a repeat appointment rate: the percentage of eligible
customers with at least two eligible appointments in 2025.

This metric is **descriptive occurrence information** only. It does not
establish customer retention or a causal treatment effect.

## Exploratory CUPED Findings

The booking-count covariate has approximately **1.618%** coverage among
eligible synthetic customers.

The exploratory CUPED result:

- Remains approximately the same as the unadjusted no-show estimate
- Provides approximately **0.013%** bootstrap variance reduction
- Does not provide confirmed meaningful variance reduction
- Does not replace the Phase 3B primary unadjusted analysis

The sparse covariate and negligible reduction should be interpreted cautiously.

## DiD Findings and Limitations

The main unweighted synthetic no-show DiD coefficient is approximately
**-1.446 percentage points**. The appointment-weighted sensitivity is
approximately **-1.414 percentage points**.

The formal DiD design includes:

- One treated region
- One comparison region
- 11 outlets in each region
- Only two independent treatment-assignment units

The pre-treatment differential trend diagnostics are borderline concerning,
with p-values of approximately 0.0556 and 0.0515 for the unweighted and
weighted specifications.

Outlet-clustered confidence intervals and wild-cluster-bootstrap sensitivities
do not establish reliable treatment-level causal effects for this design.
The outlet-level wild-bootstrap p-values are computational sensitivities
because they do not reproduce region-level assignment.

**The DiD estimates must be presented as descriptive/associational, not as
reliable causal evidence.**

## Final Decision and Business Recommendation

**Decision: NO-GO for immediate rollout.**

For the synthetic A/B intervention:

- The no-show estimate appears favorable.
- The cancellation guardrail increases.
- Revenue is higher per valid visit, but the cancellation concern remains.

The appropriate next step is to investigate the cancellation increase and
conduct a better-designed follow-up experiment with clearer guardrail rules
and stopping thresholds.

For a future DiD or regional implementation, the design would need multiple
independently assigned treated and comparison regions or another credible
identification strategy.

This recommendation applies only to the synthetic project evidence. It does
not represent advice for a real salon organization.

## Reports and Deliverables

- [Final decision memo](reports/FINAL_DECISION_MEMO.md)
- [A/B experiment report](reports/AB_TEST_ANALYSIS_REPORT.md)
- [A/B result JSON](reports/ab_test_results.json)
- [A/B segment results](reports/ab_test_segment_results.csv)
- [DiD analysis report](reports/DID_ANALYSIS_REPORT.md)
- [Primary DiD JSON](reports/did_results.json)
- [Wild-cluster bootstrap JSON](reports/did_wild_cluster_bootstrap.json)
- [Data cleaning report](reports/DATA_CLEANING_REPORT.md)
- [EDA report](reports/EDA_REPORT.md)
- [Synthetic data dictionary](reports/SYNTHETIC_DATA_DICTIONARY.md)
- [Synthetic data quality report](reports/SYNTHETIC_DATA_QUALITY_REPORT.md)
- [Phase 1 progress report](reports/PHASE_1_PROGRESS_REPORT.md)
- [Phase 2 progress report](reports/PHASE_2_PROGRESS_REPORT.md)
- [Phase 3A progress report](reports/PHASE_3A_PROGRESS_REPORT.md)
- [Phase 3A review report](reports/PHASE_3A_REVIEW_REPORT.md)
- [Phase 3B progress report](reports/PHASE_3B_PROGRESS_REPORT.md)
- [Phase 3B review report](reports/PHASE_3B_REVIEW_REPORT.md)
- [Phase 4 progress report](reports/PHASE_4_PROGRESS_REPORT.md)
- [Phase 4 review report](reports/PHASE_4_REVIEW_REPORT.md)
- [Phase 4 final independent audit](reports/PHASE_4_FINAL_INDEPENDENT_AUDIT.md)
- [Phase 5 progress report](reports/PHASE_5_PROGRESS_REPORT.md)
- [Phase 5 review report](reports/PHASE_5_REVIEW_REPORT.md)

## Notebooks

- [Data cleaning and EDA](notebooks/01_Data_Cleaning_EDA.ipynb)
- [A/B experiment analysis](notebooks/02_AB_Test_Analysis.ipynb)
- [Difference-in-Differences analysis](notebooks/03_DiD_Analysis.ipynb)

## Reproducibility and Limitations

- The synthetic generator uses seed `20261115`.
- The A/B and CUPED bootstrap workflow uses 5,000 draws and seed `20261119`.
- The wild-cluster-bootstrap sensitivities use fixed seeds documented in
  `reports/did_wild_cluster_bootstrap.json`.
- Raw and cleaned synthetic data are separated.
- Synthetic truth metadata is not used for observed A/B or DiD estimates.
- Missing and negative revenue are not silently imputed or recoded.
- Segment estimates are exploratory and not multiplicity-adjusted.
- The repeat appointment rate is descriptive, not causal retention.
- The A/B analysis uses a customer-clustered bootstrap and explicit 2025
  population rules.
- The DiD design has only two independent assignment units.
- The data are synthetic and do not validate real operational effectiveness.

Re-running an existing analysis can overwrite existing saved JSON, CSV,
notebook, or chart outputs. Preserve or inspect reviewed outputs before
re-executing scripts.

## Academic and Portfolio Conclusion

This project demonstrates a complete synthetic experimental-analysis workflow:
workspace documentation, data generation, validation, cleaning, descriptive
EDA, A/B estimation, exploratory CUPED, historical panel analysis, sensitivity
checks, and a final decision memo.

Its strongest portfolio contribution is methodological discipline:

- Transparent denominators
- Customer-level A/B clustering
- Explicit revenue exclusions
- Careful guardrail reporting
- Synthetic-truth separation
- Conservative DiD interpretation
- Multiple independent review reports

The conclusion is a **NO-GO** for immediate rollout in the synthetic study,
with continued investigation of the cancellation effect and a call for a
better-designed follow-up. These results are demonstration artifacts, not
real business evidence.
