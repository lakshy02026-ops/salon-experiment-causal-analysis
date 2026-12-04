# Salon Experiment & Causal Analysis

> A reproducible **synthetic-data** project demonstrating appointment data
> preparation, randomized experiment analysis, exploratory CUPED adjustment,
> and a cautious review of a historical Difference-in-Differences design.

**Important:** Every dataset, chart, estimate, and finding in this repository is
synthetic. Nothing here is evidence about real salons, customers, or business
performance.

## Project overview

This project evaluates a fictional appointment-reminder intervention using
synthetic salon appointment records. It follows the analysis from data
generation and validation through cleaning, exploratory analysis, a
customer-randomized A/B comparison, an exploratory CUPED adjustment, and a
separate historical outlet-month DiD analysis.

The work emphasizes explicit analysis populations, reproducible methods,
customer-level uncertainty for repeated appointments, cancellation and revenue
guardrails, and appropriate limits on causal interpretation.

## Business problem

Missed appointments can disrupt scheduling and revenue. A salon might consider
appointment reminders to reduce no-shows, but a useful evaluation must also
check for unintended effects, including cancellations, and avoid treating
historical comparisons as causal proof when the assignment design cannot
support that conclusion.

This fictional case asks whether a reminder intervention is associated with a
change in no-shows, cancellations, and revenue per valid visit, and whether
historical or pre-period data can add credible evidence or precision.

## Objectives

- Generate and validate reproducible, intentionally imperfect synthetic data.
- Clean records transparently while preserving ambiguous and invalid values
  for audit rather than silently correcting them.
- Estimate appointment-weighted A/B outcomes with customer-clustered
  uncertainty.
- Assess cancellation and revenue guardrails alongside the primary outcome.
- Explore customer-level CUPED adjustment using pre-assignment booking history.
- Examine a separate historical panel while distinguishing descriptive
  associations from reliable treatment-level causal evidence.
- Document a conservative decision and the limitations behind it.

## Dataset and synthetic-data notice

The data were generated for development, testing, and methodology
demonstration; they are not observed business records. The generator uses seed
`20261115`. The [synthetic-truth metadata](data/metadata/synthetic_truth.json)
documents how the data were generated and which quality issues were
deliberately introduced. **Do not use it to calculate observed experiment
outcomes or claim observed estimates equal hidden effects.** The observed A/B
and DiD analyses do not use it.

The synthetic inputs include appointments, outlets, stylists, services, product
sales, customer-level experiment assignments, and a separate historical
outlet-month panel. The appointment data contain 300,000 rows before cleaning,
including 300 exact duplicate records. Other intentionally introduced issues
include unidentified walk-ins, missing and invalid values, and inconsistent
service labels. See the [synthetic data quality
report](reports/SYNTHETIC_DATA_QUALITY_REPORT.md) and [data
dictionary](reports/SYNTHETIC_DATA_DICTIONARY.md) for definitions and counts.

The A/B analysis uses 2025 appointments for identified, assigned customers at
valid outlets: **274,422 eligible appointments from 99,979 customers**. The
separate DiD panel contains **792 outlet-month observations across 22 outlets
and 36 months**.

## Technology stack

| Area | Tools |
|---|---|
| Data preparation and analysis | Python 3, pandas, NumPy |
| Statistical analysis | SciPy, Statsmodels, scikit-learn |
| Charts | Matplotlib, Seaborn |
| Notebooks | Jupyter, nbformat |
| Excel input support | openpyxl |

Dependencies are listed in [requirements.txt](requirements.txt).

## Analysis and results

### A/B test: randomized appointment reminder

Customer assignment is balanced at 50,000 control and 50,000 treatment
customers. The eligible 2025 outcome population contains 135,725 control and
138,697 treatment appointments. The primary no-show estimand is the
appointment-weighted no-show rate in each arm, with the treatment-minus-control
difference reported in percentage points.

Uncertainty is estimated using a **5,000-resample customer-clustered percentile
bootstrap** (seed `20261119`). Each bootstrap draw samples customers and keeps
all their eligible appointment rows together, reflecting the customer-level
randomization and repeated appointments.

| Outcome | Control | Treatment | Treatment minus control (95% customer-bootstrap CI) |
|---|---:|---:|---:|
| No-show rate | 11.6206% | 9.1509% | **-2.4697 pp** ([-2.6972, -2.2383]) |
| Cancellation rate | 8.3271% | 8.6426% | **+0.3154 pp** ([+0.1053, +0.5277]) |
| Revenue per valid visit | 1,106.37 | 1,154.96 | **+48.58** ([+39.43, +57.78]) |

![Appointment-weighted observed no-show rates by randomized group](reports/charts/13_ab_no_show_rates.png)

**Cancellation guardrail warning:** The cancellation rate increased by 0.3154
percentage points, and its customer-clustered 95% confidence interval is above
zero. This is an adverse guardrail and prevents a GO recommendation, despite
the favorable no-show estimate. Revenue per valid visit excludes missing and
negative revenue; zero revenue is included.

Segment estimates are exploratory and are not adjusted for multiple
comparisons. The repeat appointment rate is descriptive occurrence information,
not evidence of causal customer retention. See the [A/B analysis
report](reports/AB_TEST_ANALYSIS_REPORT.md) for population definitions,
exclusions, and detailed results.

### Difference-in-Differences (DiD): historical panel

The separate monthly panel covers January 2023 through December 2025, with 24
pre-intervention months and 12 post-intervention months. The primary
specification includes outlet and month fixed effects and a
treatment-by-post interaction.

| Analysis | Estimate | Conventional outlet-clustered 95% CI |
|---|---:|---:|
| No-show rate, unweighted | -1.446 pp | [-1.930, -0.962] pp |
| No-show rate, appointment-weighted sensitivity | -1.414 pp | [-1.895, -0.933] pp |
| Revenue per visit | -33.84 | [-65.99, -1.69] |

![Synthetic historical outlet-month no-show trends](reports/charts/19_did_no_show_trends.png)

These are **descriptive/associational estimates, not proven causal effects**.
Treatment is assigned at the region-group level, with only **one treated and
one comparison region**. The 22 outlets are nested observations, not 22
independent treatment assignments; outlet clustering does not repair this
design limitation. The pre-treatment differential trend checks are concerning
(p = 0.0556 unweighted; p = 0.0515 appointment-weighted), and the event-study
does not establish that the required parallel-trends assumption holds.
Outlet-level wild-cluster-bootstrap results are sensitivity calculations only:
they do not reproduce the region-level assignment mechanism.

![Synthetic no-show event-study estimates](reports/charts/22_did_event_study.png)

The event-study is diagnostic, not proof of parallel trends or a causal
intervention effect. See the [DiD analysis report](reports/DID_ANALYSIS_REPORT.md)
for the specification, diagnostics, and inference limitations.

### Exploratory CUPED analysis

CUPED uses a customer-level covariate: the count of appointment records booked
before `2024-12-01`. The analysis uses mean imputation plus a missing-history
indicator and does not use January 2025 outcomes as baseline information.
Only **1,618 of 99,979 eligible customers (1.618%)** have booking history.

| Method | Estimate | 95% customer-clustered bootstrap CI |
|---|---:|---:|
| Primary unadjusted A/B | -2.469673 pp | [-2.697185, -2.238347] pp |
| Exploratory booking-count CUPED | -2.469607 pp | [-2.697000, -2.238200] pp |

The bootstrap variance reduction is approximately **0.013%**. The intervals
are effectively identical; this sparse covariate provides no confirmed
meaningful precision improvement. CUPED is exploratory and does not replace
the unadjusted primary result. Details are included in the [A/B analysis
report](reports/AB_TEST_ANALYSIS_REPORT.md).

## Key findings and recommendation

1. In the synthetic randomized experiment, the treatment group has a lower
   observed no-show rate, with a customer-clustered interval below zero.
2. The cancellation rate also increases, and its interval is above zero. This
   adverse guardrail must not be overlooked.
3. Revenue per valid visit is higher in the treatment group in this synthetic
   analysis, with missing and negative revenue excluded.
4. The CUPED adjustment changes the no-show estimate negligibly and does not
   produce meaningful variance reduction.
5. The historical DiD estimates are not reliable treatment-level causal
   evidence because there are only two region-level assignment units and
   pre-trend diagnostics are concerning.

### Decision: **NO-GO for immediate rollout**

Do not recommend rollout based on these results. The A/B cancellation increase
is an adverse guardrail; the DiD design cannot support reliable causal
inference; and all data and estimates are synthetic, not evidence about an
operating salon. A follow-up evaluation would need prespecified cancellation
thresholds and stopping rules, plus a credible design with more independently
assigned regions or another defensible identification strategy. This is a
methodological conclusion about the synthetic project, not business advice for
a real organization.

The [final decision memo](reports/FINAL_DECISION_MEMO.md) summarizes the
evidence and recommendation.

## Limitations

- **Synthetic evidence only:** generated rates and effects are not empirical
  business outcomes and do not establish real-world effectiveness.
- **DiD assignment design:** one treated and one comparison region do not
  provide enough independent assignment units for reliable treatment-level
  inference; pre-trend evidence is also concerning.
- **CUPED coverage:** booking history is available for only 1.618% of eligible
  customers, and the measured variance reduction is negligible.
- **Exploratory segments:** segment estimates are not multiplicity-adjusted.
- **Revenue population:** missing and negative revenue are excluded rather than
  imputed; the reported estimand is revenue per valid visit.
- **Repeat appointments:** the metric describes appointment occurrence and
  does not measure causal retention.
- The power calculation is a simplified normal approximation, not a definitive
  confirmatory power claim.

## Project structure

```text
.
|-- data/
|   |-- metadata/       # Synthetic-generation metadata
|   |-- raw/            # Generated source tables
|   `-- processed/      # Cleaned tables and data-quality audits
|-- notebooks/          # Cleaning/EDA, A/B, and DiD notebooks
|-- reports/            # Analysis reports, result files, and charts/
|-- src/                # Generation, validation, cleaning, and analysis scripts
|-- requirements.txt
`-- README.md
```

The local `.venv/` environment, when present, is excluded from version control.

## How to run

The commands below use Windows PowerShell. From the project root, create a
virtual environment and install the declared dependencies:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Optional: run the workspace audit

```powershell
python .\src\data_audit.py
```

Running this command overwrites [reports/dataset_inventory.csv](reports/dataset_inventory.csv)
and [reports/data_audit_public.json](reports/data_audit_public.json). These
files currently preserve the historical empty-workspace audit; running the
command replaces that historical inventory with a current audit of the
synthetic raw data.

Run the reproducible generation and validation workflow:

```powershell
python .\src\generate_synthetic_data.py
python .\src\validate_synthetic_data.py
```

Then clean the data and run the analyses:

```powershell
python .\src\clean_data.py
python .\src\build_eda_notebook.py
python .\src\ab_test_analysis.py --bootstrap-samples 5000
python .\src\did_analysis.py
```

These scripts write generated data, reports, notebooks, and charts to the
project directories; rerunning them may overwrite those outputs. The generator
uses seed `20261115`; the A/B and CUPED bootstrap uses 5,000 draws and seed
`20261119`. To explore the saved notebook outputs, launch Jupyter Lab:

```powershell
python -m jupyter lab
```

## Reports and notebooks

- [Final decision memo](reports/FINAL_DECISION_MEMO.md)
- [A/B experiment analysis](reports/AB_TEST_ANALYSIS_REPORT.md)
- [Difference-in-Differences analysis](reports/DID_ANALYSIS_REPORT.md)
- [Data cleaning report](reports/DATA_CLEANING_REPORT.md)
- [Exploratory data analysis report](reports/EDA_REPORT.md)
- [Synthetic data quality report](reports/SYNTHETIC_DATA_QUALITY_REPORT.md)
- [Synthetic data dictionary](reports/SYNTHETIC_DATA_DICTIONARY.md)
- [Data cleaning and EDA notebook](notebooks/01_Data_Cleaning_EDA.ipynb)
- [A/B experiment notebook](notebooks/02_AB_Test_Analysis.ipynb)
- [DiD analysis notebook](notebooks/03_DiD_Analysis.ipynb)

## Future improvements

- Design a follow-up experiment with preregistered primary outcomes,
  cancellation guardrails, and stopping thresholds.
- For regional analysis, include multiple independently assigned treated and
  comparison regions, or use another clearly justified identification
  strategy.
- Improve the availability and quality of pre-assignment covariates before
  considering precision adjustments such as CUPED.
- Prespecify segment questions and account for multiple comparisons when
  making segment-level decisions.
- Reassess the workflow on appropriately governed, representative real-world
  data before drawing operational conclusions.
