# Synthetic Data Dictionary

All records and entities described here are fictional. Every generated CSV
includes `data_label = SYNTHETIC`. The fixed generator seed is `20261115`.
Missing values and deliberately inconsistent records are retained; see the
[data quality report](SYNTHETIC_DATA_QUALITY_REPORT.md).

## Dataset inventory

| File | Rows | Purpose |
|---|---:|---|
| `data/raw/appointments.csv` | 300,000 | Appointment-level synthetic outcomes and booking attributes |
| `data/raw/outlets.csv` | 22 | Fictional outlet reference table |
| `data/raw/stylists.csv` | 176 | Eight synthetic stylist records per outlet |
| `data/raw/services.csv` | 176 | Eight outlet-specific services per outlet, including name variants |
| `data/raw/product_sales.csv` | 72,835 | Product line-items linked to completed synthetic visits |
| `data/raw/experiment_assignments.csv` | 100,000 | One persistent A/B assignment per identified synthetic client |
| `data/raw/historical_did.csv` | 792 | Separate outlet-month historical DiD simulation (22 × 36 months) |
| `data/metadata/synthetic_truth.json` | 1 JSON document | Seed, programmed simulation effects, assumptions, and issue counts |

## Column definitions

### `appointments.csv` — 300,000 rows

| Column | Meaning |
|---|---|
| `appointment_id` | Synthetic appointment key; 300 rows are exact duplicate records with repeated keys by design |
| `client_id` | Synthetic client key; missing on 25,000 walk-in records |
| `outlet_id` | Synthetic outlet key; 300 rows contain deliberately invalid values |
| `stylist_id` | Synthetic stylist key; missing on 3,000 rows |
| `service_id` | Outlet-specific synthetic service key |
| `service_name` | Service label; haircut labels intentionally vary across outlets |
| `booking_date` | Booking date; walk-ins are booked on the appointment date |
| `appointment_date` | Appointment date in the generated 2025 appointment period |
| `booking_type` | `online`, `phone`, or `walk-in` |
| `appointment_status` | `Completed`, `No-show`, or `Cancelled`; some simulated no-shows are mislabeled as cancellations |
| `revenue` | Synthetic service revenue; zero on non-completed visits, 1,500 missing and 300 invalid negative values |
| `discount` | Synthetic discount amount |
| `experiment_group` | `control` or `treatment` for identified customers; missing for unidentified walk-ins |
| `is_repeat_visit` | Synthetic indicator for a client's subsequent generated visit |
| `customer_complaint_or_opt_out` | Synthetic binary guardrail indicator |
| `data_label` | Always `SYNTHETIC` |

### `outlets.csv` — 22 rows

| Column | Meaning |
|---|---|
| `outlet_id` | Unique synthetic outlet ID |
| `outlet_name` | Fictional Coimbatore salon label; not a real business name |
| `region_group` | Synthetic `Treatment region` or `Comparison region` assignment for historical simulation |
| `data_label` | Always `SYNTHETIC` |

### `stylists.csv` — 176 rows

| Column | Meaning |
|---|---|
| `stylist_id` | Unique synthetic stylist ID |
| `outlet_id` | Outlet to which this stylist is assigned |
| `experience_band` | Synthetic `junior`, `mid`, or `senior` category |
| `data_label` | Always `SYNTHETIC` |

### `services.csv` — 176 rows

| Column | Meaning |
|---|---|
| `service_id` | Unique outlet-specific synthetic service ID |
| `outlet_id` | Outlet offering the service |
| `service_category` | One of eight generated service categories |
| `service_name` | Display name; `Haircut`, `Hair cut`, and `Haircut Service` variants are distributed by outlet |
| `canonical_service_name` | Synthetic reference label for the service category; not applied to appointment records |
| `data_label` | Always `SYNTHETIC` |

### `product_sales.csv` — 72,835 rows

| Column | Meaning |
|---|---|
| `sale_id` | Unique synthetic product sale line ID |
| `product_id` | Synthetic product catalog ID (`SYN-PROD-001` through `SYN-PROD-024`) |
| `appointment_id` | Appointment to which the product sale is linked |
| `outlet_id` | Original synthetic outlet assignment for the appointment |
| `quantity` | Integer quantity sold on the line |
| `unit_price` | Synthetic unit price |
| `sales_amount` | `quantity × unit_price` |
| `data_label` | Always `SYNTHETIC` |

### `experiment_assignments.csv` — 100,000 rows

| Column | Meaning |
|---|---|
| `assignment_id` | Unique synthetic assignment key |
| `client_id` | Unique identified synthetic customer; one assignment per customer |
| `experiment_name` | `Smart Appointment Reminder System` |
| `assigned_group` | Reproducible, balanced `control` or `treatment` group |
| `randomization_unit` | `identified customer` |
| `assignment_probability` | Nominal per-group assignment probability, `0.5` |
| `assignment_date` | Synthetic assignment date, `2024-12-01` |
| `data_label` | Always `SYNTHETIC` |

### `historical_did.csv` — 792 rows

| Column | Meaning |
|---|---|
| `month` | Month start for a 36-month synthetic period, 2023-01 through 2025-12 |
| `outlet_id` | Outlet key |
| `region_group` | Synthetic treatment/comparison region |
| `treatment_region` | Binary region indicator |
| `post_intervention` | Binary indicator for months from 2025-01 onward |
| `intervention_active` | 1 for treatment-region observations in post period |
| `appointment_count` | Simulated monthly appointment count |
| `no_show_count` | Binomially simulated monthly no-show count |
| `no_show_rate` | `no_show_count / appointment_count` |
| `revenue_per_visit` | Independently simulated monthly revenue-per-visit value |
| `data_label` | Always `SYNTHETIC` |

### `synthetic_truth.json`

Contains the seed and row counts, quality issue counts/rates, A/B generation
probabilities and assigned effects, and historical DiD design assumptions.
It is **generation metadata only**: do not use it to calculate A/B estimates,
replace observed outcome fields, or claim empirical effects.

## Synthetic experiment and historical simulation

The randomized synthetic A/B design assigns identified synthetic customers
50:50 to normal process (control) or a WhatsApp reminder with a rescheduling
option (treatment). Treatment assignment is persistent across that customer's
appointments. Unidentified walk-in rows are not assigned. The programmed
no-show probabilities are 12.0% for control and 9.5% for treatment, with
additional programmed differences in visits, revenue multiplier, and complaint
or opt-out probability. These are simulation settings, not measured effects.

The separate historical panel contains 24 pre-intervention and 12
post-intervention months for 11 outlets in each region. It includes a
differential treatment-region pretrend and a programmed intervention beginning
in 2025-01. Parallel trends is intentionally not guaranteed.

## Generation and validation

From the project root:

```powershell
.\venv\Scripts\python.exe .\src\generate_synthetic_data.py
.\venv\Scripts\python.exe .\src\validate_synthetic_data.py
```
