import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROCESSED_DIR = os.path.join("data", "processed")
REPORTS_DIR = os.path.join("reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

def pick_col(df, candidates, fallback=None):
    for c in candidates:
        if c in df.columns:
            return c
    return fallback

# Load cleaned datasets
fund_master = pd.read_csv(os.path.join(PROCESSED_DIR, "01_fund_master.csv"))
nav_df = pd.read_csv(os.path.join(PROCESSED_DIR, "02_nav_history.csv"))
tx_df = pd.read_csv(os.path.join(PROCESSED_DIR, "08_investor_transactions.csv"))
hold_df = pd.read_csv(os.path.join(PROCESSED_DIR, "09_portfolio_holdings.csv"))
score_df = pd.read_csv("fund_scorecard.csv") if os.path.exists("fund_scorecard.csv") else None

scheme_col = pick_col(nav_df, ["amfi_code", "scheme_code", "scheme_id"], nav_df.columns[0])
name_col = pick_col(fund_master, ["scheme_name", "fund_name"], fund_master.columns[1])
nav_df["date"] = pd.to_datetime(nav_df["date"])
nav_df = nav_df.sort_values(by=[scheme_col, "date"])
nav_df["daily_return"] = nav_df.groupby(scheme_col)["nav"].pct_change()

# ---------------------------------------------------------
# 1. Historical VaR (95%) & CVaR for all 40 schemes
# ---------------------------------------------------------
var_rows = []
for code, grp in nav_df.groupby(scheme_col):
    rets = grp["daily_return"].dropna()
    if len(rets) < 30:
        continue
    var_95 = np.percentile(rets, 5)
    cvar_95 = rets[rets <= var_95].mean()
    var_rows.append({
        scheme_col: code,
        "var_95_daily": round(var_95, 6),
        "cvar_95_daily": round(cvar_95, 6),
        "var_95_pct": round(var_95 * 100, 3),
        "cvar_95_pct": round(cvar_95 * 100, 3),
        "num_days": len(rets)
    })

var_df = pd.DataFrame(var_rows)
if scheme_col in fund_master.columns:
    var_df = var_df.merge(fund_master[[scheme_col, name_col]], on=scheme_col, how="left")
var_df = var_df.sort_values("var_95_daily", ascending=True).reset_index(drop=True)
var_df.to_csv("var_cvar_report.csv", index=False)
print("\n[OK] Saved var_cvar_report.csv (Top 3 highest downside risk / worst VaR):")
print(var_df[[scheme_col, name_col, "var_95_pct", "cvar_95_pct"]].head(3).to_string(index=False))

# ---------------------------------------------------------
# 2. Rolling 90-day Sharpe Ratio (5 key funds)
# ---------------------------------------------------------
if score_df is not None and scheme_col in score_df.columns:
    key_funds = score_df[scheme_col].head(5).tolist()
else:
    key_funds = nav_df[scheme_col].unique()[:5].tolist()

plt.figure(figsize=(12, 6))
for code in key_funds:
    sub = nav_df[nav_df[scheme_col] == code].dropna(subset=["daily_return"]).copy()
    sub["roll_mean"] = sub["daily_return"].rolling(90).mean()
    sub["roll_std"] = sub["daily_return"].rolling(90).std()
    sub["roll_sharpe"] = (sub["roll_mean"] / sub["roll_std"]) * np.sqrt(252)
    label_match = fund_master.loc[fund_master[scheme_col] == code, name_col]
    label = str(label_match.iloc[0])[:28] if len(label_match) > 0 else str(code)
    plt.plot(sub["date"], sub["roll_sharpe"], label=label, linewidth=1.5)

plt.axhline(0, color="black", linestyle="--", linewidth=0.8, alpha=0.6)
plt.title("Rolling 90-Day Sharpe Ratio — Top 5 Key Funds")
plt.xlabel("Date")
plt.ylabel("Annualized Rolling 90-Day Sharpe")
plt.legend(loc="best", fontsize=8)
plt.grid(True, alpha=0.3)
plt.tight_layout()
chart_path = os.path.join(REPORTS_DIR, "rolling_sharpe_chart.png")
plt.savefig(chart_path, dpi=150)
plt.close()
print(f"\n[OK] Saved rolling Sharpe chart to {chart_path}")

# ---------------------------------------------------------
# 3. Investor Cohort Analysis (by first transaction year)
# ---------------------------------------------------------
inv_col = pick_col(tx_df, ["investor_id", "client_id", "folio_id"], tx_df.columns[1])
tx_date_col = pick_col(tx_df, ["transaction_date", "date"], "date")
amt_col = pick_col(tx_df, ["amount_inr", "amount", "transaction_amount"], "amount_inr")
tx_scheme_col = pick_col(tx_df, ["amfi_code", "scheme_code", "scheme_name"], scheme_col)

tx_df[tx_date_col] = pd.to_datetime(tx_df[tx_date_col], errors="coerce")
tx_df = tx_df.dropna(subset=[tx_date_col, inv_col])

first_tx = tx_df.groupby(inv_col)[tx_date_col].min().dt.year.rename("cohort_year")
tx_cohort = tx_df.merge(first_tx, on=inv_col, how="left")

cohort_summary = tx_cohort.groupby("cohort_year").agg(
    investors=(inv_col, "nunique"),
    avg_sip_amount=(amt_col, lambda s: s[tx_cohort.loc[s.index, "transaction_type"].str.upper() == "SIP"].mean() if "transaction_type" in tx_cohort.columns else s.mean()),
    total_invested=(amt_col, "sum"),
    top_fund=(tx_scheme_col, lambda s: s.value_counts().index[0] if len(s) > 0 else "N/A")
).round(2)
print("\n=== Investor Cohort Analysis ===")
print(cohort_summary.to_string())

# ---------------------------------------------------------
# 4. SIP Continuity Analysis (6+ SIPs, gap > 35 days = at-risk)
# ---------------------------------------------------------
if "transaction_type" in tx_df.columns:
    sip_only = tx_df[tx_df["transaction_type"].str.upper() == "SIP"].sort_values([inv_col, tx_date_col])
else:
    sip_only = tx_df.sort_values([inv_col, tx_date_col])

sip_counts = sip_only.groupby(inv_col).size()
eligible_investors = sip_counts[sip_counts >= 6].index
sip_elig = sip_only[sip_only[inv_col].isin(eligible_investors)].copy()
sip_elig["gap_days"] = sip_elig.groupby(inv_col)[tx_date_col].diff().dt.days

avg_gaps = sip_elig.groupby(inv_col)["gap_days"].mean().dropna()
at_risk_count = (avg_gaps > 35).sum()
total_elig = len(avg_gaps)
continuity_rate = ((total_elig - at_risk_count) / total_elig * 100) if total_elig > 0 else 0
print(f"\n=== SIP Continuity Analysis (6+ SIPs) ===")
print(f"Eligible investors: {total_elig} | At-risk (avg gap > 35d): {at_risk_count} | Continuity rate: {continuity_rate:.1f}%")

# ---------------------------------------------------------
# 5. Sector HHI Concentration (Herfindahl-Hirschman Index)
# ---------------------------------------------------------
h_scheme_col = pick_col(hold_df, ["amfi_code", "scheme_code", "scheme_name"], hold_df.columns[0])
sec_col = pick_col(hold_df, ["sector", "sector_name"], hold_df.columns[1])
wt_col = pick_col(hold_df, ["weight_pct", "weight", "allocation_pct", "allocation"], hold_df.select_dtypes(include="number").columns[-1])

sec_weights = hold_df.groupby([h_scheme_col, sec_col])[wt_col].sum().reset_index()
sec_weights["weight_sq"] = sec_weights[wt_col] ** 2
hhi_df = sec_weights.groupby(h_scheme_col)["weight_sq"].sum().reset_index().rename(columns={"weight_sq": "sector_hhi"})
hhi_df = hhi_df.sort_values("sector_hhi", ascending=False)
print("\n=== Top 5 Most Concentrated Funds (Sector HHI) ===")
print(hhi_df.head(5).to_string(index=False))