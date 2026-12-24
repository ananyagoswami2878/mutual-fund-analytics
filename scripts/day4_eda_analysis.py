import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go

PROCESSED_DIR = os.path.join("data", "processed")
OUT_DIR = os.path.join("reports", "eda_charts")
os.makedirs(OUT_DIR, exist_ok=True)
sns.set_theme(style="whitegrid")

# Helper to pick the first matching column name
def pick_col(df, candidates, fallback=None):
    for c in candidates:
        if c in df.columns:
            return c
    return fallback

# Load all cleaned datasets
fund_master = pd.read_csv(os.path.join(PROCESSED_DIR, "01_fund_master.csv"))
nav_df = pd.read_csv(os.path.join(PROCESSED_DIR, "02_nav_history.csv"))
aum_df = pd.read_csv(os.path.join(PROCESSED_DIR, "03_aum_by_fund_house.csv"))
sip_df = pd.read_csv(os.path.join(PROCESSED_DIR, "04_monthly_sip_inflows.csv"))
cat_df = pd.read_csv(os.path.join(PROCESSED_DIR, "05_category_inflows.csv"))
folio_df = pd.read_csv(os.path.join(PROCESSED_DIR, "06_industry_folio_count.csv"))
perf_df = pd.read_csv(os.path.join(PROCESSED_DIR, "07_scheme_performance.csv"))
tx_df = pd.read_csv(os.path.join(PROCESSED_DIR, "08_investor_transactions.csv"))
hold_df = pd.read_csv(os.path.join(PROCESSED_DIR, "09_portfolio_holdings.csv"))

nav_df["date"] = pd.to_datetime(nav_df["date"])

# ---------------------------------------------------------
# 1. NAV Trend Analysis (All 40 schemes 2022-2026) - Plotly
# ---------------------------------------------------------
scheme_col = pick_col(nav_df, ["amfi_code", "scheme_code", "scheme_id"], nav_df.columns[0])
nav_col = pick_col(nav_df, ["nav"], "nav")
fig_nav = px.line(
    nav_df.sort_values("date"),
    x="date", y=nav_col, color=scheme_col,
    title="Daily NAV Trend — All 40 Schemes (2022–2026)"
)
fig_nav.add_vrect(x0="2023-01-01", x1="2023-12-31", fillcolor="green", opacity=0.1,
                  annotation_text="2023 Bull Run", annotation_position="top left")
fig_nav.add_vrect(x0="2024-06-01", x1="2024-12-31", fillcolor="red", opacity=0.1,
                  annotation_text="2024 Correction", annotation_position="top right")
fig_nav.write_html(os.path.join(OUT_DIR, "01_nav_trend_all_40_plotly.html"))

# PNG version for report
plt.figure(figsize=(12, 6))
for code, grp in nav_df.groupby(scheme_col):
    plt.plot(grp["date"], grp[nav_col], alpha=0.35, linewidth=0.9)
plt.axvspan(pd.Timestamp("2023-01-01"), pd.Timestamp("2023-12-31"), color="green", alpha=0.1, label="2023 Bull Run")
plt.axvspan(pd.Timestamp("2024-06-01"), pd.Timestamp("2024-12-31"), color="red", alpha=0.1, label="2024 Correction")
plt.title("Daily NAV Trend — All 40 Schemes (2022–2026)")
plt.xlabel("Date"); plt.ylabel("NAV (INR)"); plt.legend(); plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "01_nav_trend_all_40.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 2. AUM Growth Grouped Bar Chart (2022-2025) - Seaborn
# ---------------------------------------------------------
fh_col = pick_col(aum_df, ["fund_house", "amc_name", "amc"], aum_df.columns[0])
yr_col = pick_col(aum_df, ["year", "date", "month"], aum_df.columns[1])
aum_val = pick_col(aum_df, ["aum_crore", "aum", "aum_cr", "avg_aum_cr"], aum_df.select_dtypes(include="number").columns[-1])
aum_plot = aum_df.copy()
if yr_col != "year":
    aum_plot["year"] = pd.to_datetime(aum_plot[yr_col], errors="coerce").dt.year.fillna(aum_plot[yr_col])
    yr_col = "year"
top_houses = aum_plot.groupby(fh_col)[aum_val].max().nlargest(10).index
aum_top = aum_plot[aum_plot[fh_col].isin(top_houses)]

plt.figure(figsize=(12, 6))
sns.barplot(data=aum_top, x=yr_col, y=aum_val, hue=fh_col, errorbar=None)
plt.title("AUM Growth by Top Fund Houses (2022–2025) — Highlighting SBI Dominance (~₹12.5L Cr)")
plt.xlabel("Year"); plt.ylabel("AUM (₹ Crore)")
plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "02_aum_growth_by_fund_house.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 3. SIP Inflow Time-Series (Jan 2022 - Dec 2025) - Plotly + PNG
# ---------------------------------------------------------
sip_date = pick_col(sip_df, ["month", "date", "period"], sip_df.columns[0])
sip_val = pick_col(sip_df, ["sip_inflow_crore", "inflow_crore", "sip_inflow", "amount_crore", "amount"], sip_df.select_dtypes(include="number").columns[-1])
sip_df["parsed_date"] = pd.to_datetime(sip_df[sip_date], errors="coerce")
sip_sorted = sip_df.sort_values("parsed_date")
max_row = sip_sorted.loc[sip_sorted[sip_val].idxmax()]

fig_sip = px.line(sip_sorted, x="parsed_date", y=sip_val, markers=True,
                  title="Monthly SIP Inflows (Jan 2022 – Dec 2025)")
fig_sip.add_annotation(
    x=max_row["parsed_date"], y=max_row[sip_val],
    text=f"All-Time High: ₹{max_row[sip_val]:,.0f} Cr", showarrow=True, arrowhead=2
)
fig_sip.write_html(os.path.join(OUT_DIR, "03_sip_inflow_timeseries_plotly.html"))

plt.figure(figsize=(11, 5))
plt.plot(sip_sorted["parsed_date"], sip_sorted[sip_val], marker="o", linewidth=2, color="#1f77b4")
plt.annotate(f"All-Time High\n₹{max_row[sip_val]:,.0f} Cr (Dec 2025)",
             xy=(max_row["parsed_date"], max_row[sip_val]),
             xytext=(-90, -40), textcoords="offset points",
             arrowprops=dict(arrowstyle="->", color="red"), fontsize=9, fontweight="bold", color="red")
plt.title("Monthly SIP Inflow Trend (Jan 2022 – Dec 2025)")
plt.xlabel("Month"); plt.ylabel("SIP Inflow (₹ Crore)"); plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "03_sip_inflow_timeseries.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 4. Category Inflow Heatmap - Seaborn
# ---------------------------------------------------------
cat_date = pick_col(cat_df, ["month", "date", "period"], cat_df.columns[0])
cat_col = pick_col(cat_df, ["category", "fund_category"], cat_df.columns[1])
cat_val = pick_col(cat_df, ["net_inflow_crore", "net_inflow", "inflow_crore", "inflow"], cat_df.select_dtypes(include="number").columns[-1])
cat_pivot = cat_df.pivot_table(index=cat_col, columns=cat_date, values=cat_val, aggfunc="sum").fillna(0)
plt.figure(figsize=(14, 6))
sns.heatmap(cat_pivot, cmap="RdYlGn", center=0, linewidths=0.3)
plt.title("Category Net Inflow Heatmap (Months × Fund Categories)")
plt.xlabel("Month"); plt.ylabel("Fund Category"); plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "04_category_inflow_heatmap.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 5, 6, 7. Investor Demographics (Age Pie, SIP Box Plot, Gender Split)
# ---------------------------------------------------------
age_col = pick_col(tx_df, ["age_group", "age_bracket", "age"])
amt_col = pick_col(tx_df, ["amount", "sip_amount", "transaction_amount"], tx_df.select_dtypes(include="number").columns[-1])
gen_col = pick_col(tx_df, ["gender", "sex"])

if age_col:
    plt.figure(figsize=(7, 7))
    tx_df[age_col].value_counts().plot(kind="pie", autopct="%1.1f%%", startangle=90, cmap="Set3")
    plt.title("Investor Distribution by Age Group"); plt.ylabel("")
    plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "05_age_group_pie.png"), dpi=150); plt.close()

    plt.figure(figsize=(10, 5))
    sip_tx = tx_df[tx_df["transaction_type"].str.upper() == "SIP"] if "transaction_type" in tx_df.columns else tx_df
    sns.boxplot(data=sip_tx, x=age_col, y=amt_col, showfliers=False, palette="Blues")
    plt.title("SIP Amount Distribution by Age Group (Outliers Hidden)")
    plt.xlabel("Age Group"); plt.ylabel("SIP Amount (INR)"); plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "06_sip_amount_by_age_boxplot.png"), dpi=150); plt.close()

if gen_col:
    plt.figure(figsize=(6, 6))
    tx_df[gen_col].value_counts().plot(kind="pie", autopct="%1.1f%%", startangle=90, colors=["#4c72b0", "#dd8452", "#55a868"])
    plt.title("Investor Gender Split"); plt.ylabel("")
    plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "07_gender_split_pie.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 8 & 9. Geographic Distribution (State Bar + T30 vs B30 Pie)
# ---------------------------------------------------------
state_col = pick_col(tx_df, ["state", "investor_state"])
tier_col = pick_col(tx_df, ["city_tier", "tier", "t30_b30"])

if state_col:
    state_sip = tx_df.groupby(state_col)[amt_col].sum().sort_values(ascending=True).tail(15)
    plt.figure(figsize=(10, 6))
    state_sip.plot(kind="barh", color="#2b8cbe")
    plt.title("Top 15 States by Total SIP/Transaction Amount")
    plt.xlabel("Total Amount (INR)"); plt.ylabel("State"); plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "08_sip_by_state_barh.png"), dpi=150); plt.close()

if tier_col:
    plt.figure(figsize=(6, 6))
    tx_df[tier_col].value_counts().plot(kind="pie", autopct="%1.1f%%", startangle=90, colors=["#66c2a5", "#fc8d62"])
    plt.title("T30 vs B30 City Tier Distribution"); plt.ylabel("")
    plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "09_t30_vs_b30_pie.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 10. Industry Folio Count Growth (13.26 Cr -> 26.12 Cr)
# ---------------------------------------------------------
f_date = pick_col(folio_df, ["date", "month", "quarter", "period"], folio_df.columns[0])
f_val = pick_col(folio_df, ["folio_count_crore", "folios_crore", "folio_count", "total_folios"], folio_df.select_dtypes(include="number").columns[-1])
folio_df["parsed_date"] = pd.to_datetime(folio_df[f_date], errors="coerce")
f_sorted = folio_df.sort_values("parsed_date") if folio_df["parsed_date"].notna().sum() > 0 else folio_df
x_vals = f_sorted["parsed_date"] if folio_df["parsed_date"].notna().sum() > 0 else f_sorted[f_date].astype(str)

plt.figure(figsize=(11, 5))
plt.plot(x_vals, f_sorted[f_val], marker="o", linewidth=2.2, color="#2ca02c")
plt.scatter([x_vals.iloc[0], x_vals.iloc[-1]], [f_sorted[f_val].iloc[0], f_sorted[f_val].iloc[-1]], color="red", zorder=5)
plt.annotate(f"Start: {f_sorted[f_val].iloc[0]:.2f} Cr", (x_vals.iloc[0], f_sorted[f_val].iloc[0]), textcoords="offset points", xytext=(10, 10))
plt.annotate(f"Latest: {f_sorted[f_val].iloc[-1]:.2f} Cr", (x_vals.iloc[-1], f_sorted[f_val].iloc[-1]), textcoords="offset points", xytext=(-70, -18))
plt.title("Industry Folio Count Growth (Jan 2022 – Dec 2025)")
plt.xlabel("Period"); plt.ylabel("Folios (Crore)"); plt.xticks(rotation=30); plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "10_folio_count_growth.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 11. NAV Return Correlation Matrix (10 selected funds) - Seaborn
# ---------------------------------------------------------
nav_pivot = nav_df.pivot_table(index="date", columns=scheme_col, values=nav_col).pct_change().dropna(how="all")
top10_codes = nav_pivot.columns[:10]
corr_mat = nav_pivot[top10_codes].corr()
plt.figure(figsize=(10, 8))
sns.heatmap(corr_mat, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1)
plt.title("Pairwise Daily Return Correlation Matrix (10 Selected Funds)")
plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "11_nav_return_correlation_matrix.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# 12. Sector Allocation Donut (portfolio_holdings.csv)
# ---------------------------------------------------------
sec_col = pick_col(hold_df, ["sector", "sector_name"], hold_df.columns[1])
wt_col = pick_col(hold_df, ["weight_pct", "weight", "allocation_pct", "allocation"], hold_df.select_dtypes(include="number").columns[-1])
sec_agg = hold_df.groupby(sec_col)[wt_col].sum().sort_values(ascending=False).head(10)
plt.figure(figsize=(8, 8))
wedges, texts, autotexts = plt.pie(sec_agg, labels=sec_agg.index, autopct="%1.1f%%", startangle=90, wedgeprops=dict(width=0.4))
plt.title("Sector Allocation Donut (Top 10 Sectors — Equity Holdings)")
plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "12_sector_allocation_donut.png"), dpi=150); plt.close()

# ---------------------------------------------------------
# Bonus Charts (13-16) to ensure 15+ charts total
# ---------------------------------------------------------
# 13. Transaction Type Breakdown
if "transaction_type" in tx_df.columns:
    plt.figure(figsize=(7, 5))
    sns.countplot(data=tx_df, x="transaction_type", palette="viridis")
    plt.title("Transaction Count by Type (SIP vs Lumpsum vs Redemption)")
    plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "13_transaction_type_count.png"), dpi=150); plt.close()

# 14. KYC Status Distribution
if "kyc_status" in tx_df.columns:
    plt.figure(figsize=(7, 5))
    tx_df["kyc_status"].value_counts().plot(kind="bar", color="#7570b3")
    plt.title("Investor KYC Status Distribution"); plt.xticks(rotation=0)
    plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "14_kyc_status_distribution.png"), dpi=150); plt.close()

# 15. Expense Ratio Distribution
exp_col = pick_col(perf_df, ["expense_ratio"])
if exp_col:
    plt.figure(figsize=(8, 5))
    sns.histplot(perf_df[exp_col].dropna(), bins=15, kde=True, color="#e7298a")
    plt.title("Distribution of Fund Expense Ratios (%)"); plt.xlabel("Expense Ratio (%)")
    plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "15_expense_ratio_histogram.png"), dpi=150); plt.close()

# 16. Daily Return Histogram (All Schemes)
nav_df["daily_ret"] = nav_df.groupby(scheme_col)[nav_col].pct_change()
plt.figure(figsize=(8, 5))
sns.histplot(nav_df["daily_ret"].dropna(), bins=60, kde=True, color="#66a61e")
plt.title("Distribution of Daily Returns Across All 40 Schemes")
plt.xlabel("Daily Return"); plt.xlim(-0.06, 0.06)
plt.tight_layout(); plt.savefig(os.path.join(OUT_DIR, "16_daily_return_histogram.png"), dpi=150); plt.close()

print(f"[OK] Saved all EDA charts to {OUT_DIR}")
print("Files generated:", len(os.listdir(OUT_DIR)))