# Data Cleaning Report

**Synthetic-data finding notice:** All findings below describe fictional
synthetic records. This report does not describe real salons or real customers.

## Scope

Phase 3A cleaned analytical copies only. Files under `data/raw/` were read and
were not modified. The script is `src/clean_data.py`.

## Row counts

| Dataset | Original rows | Cleaned rows | Removed |
|---|---:|---:|---:|
| Appointments | 300,000 | 299,700 | 300 duplicate extra occurrences |
| Outlets | 22 | 22 | 0 |
| Stylists | 176 | 176 | 0 |
| Services | 176 | 176 | 0 |
| Product sales | 72,835 | 72,835 | 0 |
| Experiment assignments | 100,000 | 100,000 | 0 |
| Historical DiD | 792 | 792 | 0 |

The 300 removed appointment rows are extra exact occurrences. The first
occurrence of each duplicate key/row is retained. Full extra occurrences are
audited in `data/processed/duplicate_appointment_audit.csv`.

## Cleaning decisions

| Issue | Original affected | Action | Retained or removed |
|---|---:|---|---|
| Exact duplicate appointments | 300 | Kept first exact occurrence and removed each extra exact occurrence | 299,700 retained; 300 removed |
| Missing client ID | 25,000 | Preserved missing value; added identification flags | 299,700 retained |
| Missing stylist ID | 3,000 | Preserved missing value; added missing-stylist flag | 299,700 retained |
| Invalid outlet ID | 300 | Preserved ID; added invalid-outlet flag | 299,700 retained |
| Missing revenue | 1,500 | Preserved missing value; added missing/valid-revenue flags | 299,700 retained |
| Negative revenue | 300 | Preserved negative value; added negative/valid-revenue flags | 299,700 retained |
| Inconsistent service names | 23,832 in cleaned appointments | Mapped canonical names from `service_id`; preserved raw name | 299,700 retained |
| Cancellations requiring no-show review | 25,452 cancelled cleaned rows | Added review flag to cancelled rows; did not relabel status | 299,700 retained |
| Experiment assignment | 0 missing; 0 inconsistent | Joined assignments and added consistency flags | 299,700 retained |
| Product-sales links | 66 outlet mismatches; 0 unlinked | Preserved sales and added relationship flags | 72,835 retained |

The duplicate removal affected count is the extra occurrence count. It is
smaller in some issue counts than Phase 2 raw counts because duplicate copies
were deliberately selected to avoid overlapping some injected issues.

## Domain decisions

### Client identity

Missing `client_id` values are preserved as missing and marked
`missing_client_id_flag = True`. A missing ID is not interpreted as a new
customer, and no identifier is generated.

### Stylist identity

Missing stylist IDs remain missing. The cleaned table includes an explicit
`missing_stylist_id_flag`. Stylist-outlet mismatches are also auditable with
`invalid_stylist_outlet_flag`.

### Outlet identity

Invalid outlet IDs are retained and flagged. The cleaned table does not
substitute a known outlet because that would invent an allocation.

### Revenue

Missing and negative revenue values are not imputed or transformed. Negative
values are considered invalid in `valid_revenue_flag`. A zero revenue is not
automatically invalid; non-completed synthetic visits can legitimately have
zero in this data model.

### Appointment and service relationships

The cleaned table preserves `raw_service_name`, adds the catalog
`canonical_service_name`, and sets `service_name` to the canonical value only
when a deterministic `service_id` mapping exists. Service and stylist outlet
consistency flags are included.

### Cancellations and no-shows

The script does not infer that every cancellation is a no-show. Every observed
`Cancelled` row receives `possible_mislabeled_no_show_flag = True` as a review
population. The original status is retained and no row is relabelled.
No synthetic truth metadata was used to replace outcome labels.

### Product sales

All product-sales rows are retained. No unlinked appointment IDs were found.
Sixty-six linked sales rows have outlet mismatches because an invalid
appointment outlet cannot be represented by the original sales outlet lookup.
This is retained for audit rather than deleted.

### Experiment assignments

Customer assignments are joined to appointments only as a derived
`assigned_group`. No missing assignments or observed-versus-assigned
inconsistencies were found. Walk-in rows remain unidentified and do not receive
an assignment.

## Processed outputs

- `appointments_clean.csv`
- `outlets_clean.csv`
- `stylists_clean.csv`
- `services_clean.csv`
- `product_sales_clean.csv`
- `experiment_assignments_clean.csv`
- `historical_did_clean.csv`
- `duplicate_appointment_audit.csv`
- `cleaning_decisions.csv`
- `cleaning_summary.json`

## Limitations

- A review flag does not prove a cancelled record was a no-show.
- Exact duplicate removal relies on whole-row equality and does not establish
  all possible operational duplicate events.
- Missing and negative revenue remain unsuitable for revenue totals without
  explicit valid-revenue filters.
- Canonical service mapping depends on the synthetic service catalog.
