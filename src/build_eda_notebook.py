from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[1]


def md(text):
    return nbf.v4.new_markdown_cell(text)


def code(text):
    return nbf.v4.new_code_cell(text)


nb = nbf.v4.new_notebook()
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.13"},
}

setup = """from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
ROOT = Path.cwd().resolve()
if ROOT.name == "notebooks":
    ROOT = ROOT.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "reports" / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

a = pd.read_csv(PROCESSED / "appointments_clean.csv", parse_dates=["booking_date", "appointment_date"])
sales = pd.read_csv(PROCESSED / "product_sales_clean.csv")
assignments = pd.read_csv(PROCESSED / "experiment_assignments_clean.csv")
outlets = pd.read_csv(PROCESSED / "outlets_clean.csv")
stylists = pd.read_csv(PROCESSED / "stylists_clean.csv")
services = pd.read_csv(PROCESSED / "services_clean.csv")
print({"appointments_clean": len(a), "sales_clean": len(sales), "assignments": len(assignments)})
"""

nb.cells = [
    md("# Phase 3A - Synthetic Data Cleaning and Exploratory Data Analysis\n\n**Synthetic-data finding notice:** This notebook analyzes fictional generated records only. It does not estimate real business performance or experiment effects."),
    code(setup),
]

charts = [
    ("1. Appointment volume over time",
     """monthly = a.groupby(a["appointment_date"].dt.to_period("M")).size()
monthly.index = monthly.index.to_timestamp()
fig, ax = plt.subplots(figsize=(11,5))
ax.plot(monthly.index, monthly.values, marker="o", linewidth=2)
ax.set(title="Synthetic Appointment Volume by Month", xlabel="Appointment month", ylabel="Appointment count")
ax.tick_params(axis="x", rotation=45)
fig.tight_layout()
fig.savefig(CHARTS / "01_appointment_volume_over_time.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** The chart shows monthly volume in the cleaned synthetic calendar. It is not real Coimbatore salon demand."),
    ("2. Appointment status distribution",
     """status_counts = a["appointment_status"].value_counts()
fig, ax = plt.subplots(figsize=(8,5))
sns.barplot(x=status_counts.index, y=status_counts.values, ax=ax, hue=status_counts.index, legend=False)
ax.set(title="Synthetic Appointment Status Distribution", xlabel="Appointment status", ylabel="Appointment count")
fig.tight_layout()
fig.savefig(CHARTS / "02_appointment_status_distribution.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** Status totals use observed labels after exact duplicate removal. Cancelled records are not relabelled."),
    ("3. No-show and cancellation rates",
     """pct = a["appointment_status"].value_counts(normalize=True).mul(100)
values = [pct.get("No-show", 0), pct.get("Cancelled", 0)]
labels = ["Observed No-show", "Observed Cancelled"]
fig, ax = plt.subplots(figsize=(7,5))
sns.barplot(x=labels, y=values, ax=ax, hue=labels, legend=False)
ax.set(title="Synthetic Observed No-show and Cancellation Rates", xlabel="Observed outcome label", ylabel="Percent of cleaned appointments")
fig.tight_layout()
fig.savefig(CHARTS / "03_no_show_cancellation_rates.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** These are observed label rates. Cancellation rows remain candidates for review, not confirmed no-shows."),
    ("4. Revenue distribution",
     """valid_revenue = a.loc[a["valid_revenue_flag"] & (a["revenue"] > 0), "revenue"]
fig, ax = plt.subplots(figsize=(9,5))
sns.histplot(valid_revenue, bins=60, ax=ax)
ax.set(title="Distribution of Positive, Valid Synthetic Revenue", xlabel="Revenue", ylabel="Appointment count")
fig.tight_layout()
fig.savefig(CHARTS / "04_revenue_distribution.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** Missing and negative revenue are excluded only from this valid-revenue chart and remain retained in the cleaned data."),
    ("5. Revenue by outlet",
     """rev = a.loc[a["valid_revenue_flag"]].groupby("outlet_id")["revenue"].sum().sort_values(ascending=False)
names = outlets.set_index("outlet_id")["outlet_name"].to_dict()
rev.index = [names.get(x, x) for x in rev.index]
fig, ax = plt.subplots(figsize=(12,6))
sns.barplot(x=rev.index, y=rev.values, ax=ax, hue=rev.index, legend=False)
ax.set(title="Synthetic Revenue by Outlet", xlabel="Outlet", ylabel="Valid revenue sum")
ax.tick_params(axis="x", rotation=75)
fig.tight_layout()
fig.savefig(CHARTS / "05_revenue_by_outlet.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** Valid revenue totals by synthetic outlet exclude missing and negative values. These are not real outlet results."),
    ("6. Service popularity",
     """counts = a["service_name"].value_counts().sort_values()
fig, ax = plt.subplots(figsize=(10,6))
sns.barplot(x=counts.values, y=counts.index, ax=ax, hue=counts.index, legend=False)
ax.set(title="Synthetic Service Popularity", xlabel="Appointment count", ylabel="Standardized service name")
fig.tight_layout()
fig.savefig(CHARTS / "06_service_popularity.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** Canonical service names come from the synthetic catalog and appointment rows have been mapped by service ID."),
    ("7. Booking type distribution",
     """counts = a["booking_type"].value_counts()
fig, ax = plt.subplots(figsize=(8,5))
sns.barplot(x=counts.index, y=counts.values, ax=ax, hue=counts.index, legend=False)
ax.set(title="Synthetic Booking Type Distribution", xlabel="Booking type", ylabel="Appointment count")
fig.tight_layout()
fig.savefig(CHARTS / "07_booking_type_distribution.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** This is a descriptive generated booking-channel mix, not real customer behavior."),
    ("8. Walk-in vs identified customer analysis",
     """label = a["is_identified_customer"].map({True:"Identified", False:"Unidentified / walk-in"})
counts = label.value_counts()
fig, ax = plt.subplots(figsize=(8,5))
sns.barplot(x=counts.index, y=counts.values, ax=ax, hue=counts.index, legend=False)
ax.set(title="Synthetic Identified vs Unidentified Appointments", xlabel="Customer identification", ylabel="Appointment count")
fig.tight_layout()
fig.savefig(CHARTS / "08_walkin_vs_identified.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** Missing IDs remain unidentified; they are not recoded as identifiable new customers."),
    ("9. Stylist-level appointment volume",
     """counts = a["stylist_id"].value_counts(dropna=True).sort_values(ascending=False).head(30)
fig, ax = plt.subplots(figsize=(12,6))
sns.barplot(x=counts.index, y=counts.values, ax=ax, hue=counts.index, legend=False)
ax.set(title="Synthetic Appointment Volume - Top 30 Stylists", xlabel="Stylist ID", ylabel="Appointment count")
ax.tick_params(axis="x", rotation=75)
fig.tight_layout()
fig.savefig(CHARTS / "09_stylist_volume.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** The top-stylist chart excludes missing IDs; missing stylist assignments remain audited in the cleaned table."),
    ("10. Product-sales analysis",
     """summary = sales.groupby("product_id").agg(sales_rows=("sale_id","size"), quantity=("quantity","sum"), sales_amount=("sales_amount","sum")).sort_values("sales_amount", ascending=False).head(15)
fig, ax = plt.subplots(figsize=(11,6))
sns.barplot(x=summary.index, y=summary["sales_amount"], ax=ax, hue=summary.index, legend=False)
ax.set(title="Synthetic Product Sales Amount - Top 15 Products", xlabel="Product ID", ylabel="Sales amount")
ax.tick_params(axis="x", rotation=75)
fig.tight_layout()
fig.savefig(CHARTS / "10_product_sales.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** Product totals are synthetic line-level sales. Sales relationship flags should be considered before later joins."),
    ("11. Missing-value analysis",
     """cols = ["client_id","stylist_id","revenue","outlet_id","service_id","experiment_group"]
missing = a[cols].isna().sum().sort_values()
fig, ax = plt.subplots(figsize=(9,5))
sns.barplot(x=missing.values, y=missing.index, ax=ax, hue=missing.index, legend=False)
ax.set(title="Missing Values in Key Synthetic Appointment Fields", xlabel="Missing value count", ylabel="Field")
fig.tight_layout()
fig.savefig(CHARTS / "11_missing_values.png", dpi=150, bbox_inches="tight")
plt.show()""",
     "**Interpretation:** Missing values remain missing. Explicit flags preserve traceability instead of inventing replacements."),
]

for title, plot_code, interpretation in charts:
    nb.cells.append(md(f"## {title}"))
    nb.cells.append(code(plot_code))
    nb.cells.append(md(interpretation))

readiness = """identified = int(a["is_identified_customer"].sum())
identified_clients = set(a.loc[a["is_identified_customer"], "client_id"].dropna())
control_clients = set(assignments.loc[assignments["assigned_group"].eq("control"), "client_id"])
treatment_clients = set(assignments.loc[assignments["assigned_group"].eq("treatment"), "client_id"])
print("Identified appointment rows:", identified)
print("Unique identified customers:", len(identified_clients))
print("Unique control customers:", len(control_clients))
print("Unique treatment customers:", len(treatment_clients))
print("Missing assignments:", int(a["missing_experiment_assignment_flag"].sum()))
print("Inconsistent assignments:", int(a["experiment_assignment_inconsistent_flag"].sum()))
print(a.dropna(subset=["client_id"]).groupby("client_id").size().describe(percentiles=[0.25,0.5,0.75,0.95]).to_string())
"""

coverage = """coverage = a.dropna(subset=["assigned_group","outlet_id"]).groupby(["outlet_id","assigned_group"]).size().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(12,6))
coverage.plot(kind="bar", ax=ax)
ax.set(title="Synthetic Treatment and Control Appointment Coverage by Outlet", xlabel="Outlet ID", ylabel="Appointment count")
ax.legend(title="Assigned group")
ax.tick_params(axis="x", rotation=75)
fig.tight_layout()
fig.savefig(CHARTS / "12_experiment_coverage_by_outlet.png", dpi=150, bbox_inches="tight")
plt.show()"""

nb.cells.append(md("## 12. Experiment readiness checks"))
nb.cells.append(code(readiness))
nb.cells.append(code(coverage))
nb.cells.append(md("**Interpretation:** This chart shows synthetic assigned-group appointment coverage. It does not calculate a treatment effect or claim experiment success."))

output = ROOT / "notebooks" / "01_Data_Cleaning_EDA.ipynb"
output.parent.mkdir(parents=True, exist_ok=True)
nbformat_write = nbf.write
nbformat_write(nb, output)
print(output)
