import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

PROCESSED_DIR = os.path.join("data", "processed")
REPORTS_DIR = os.path.join("reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# 1. Load cleaned datasets
fund_master = pd.read_csv(os.path.join(PROCESSED_DIR, "01_fund_master.csv"))
nav_df = pd.read_csv(os.path.join(PROCESSED_DIR, "02_nav_history.csv"))
perf_df = pd.read_csv(os.path.join(PROCESSED_DIR, "07_scheme_performance.csv"))
bench_df = pd.read_csv(os.path.join(PROCESSED_DIR, "10_benchmark_indices.csv"))

# Parse dates
nav_df["date"] = pd.to_datetime(nav_df["date"])
bench_df["date"] = pd.to_datetime(bench_df["date"])

# Identify scheme ID & name columns dynamically
scheme_col = "amfi_code" if "amfi_code" in nav_df.columns else "scheme_code"
name_col = "scheme_name" if "scheme_name" in fund_master.columns else fund_master.columns[1]

# 2. Compute daily returns: nav_t / nav_{t-1} - 1
nav_df = nav_df.sort_values(by=[scheme_col, "date"])
nav_df["daily_return"] = nav_df.groupby(scheme_col)["nav"].pct_change()

print("=== Daily Return Distribution Check ===")
print(nav_df["daily_return"].describe())

# 3. Prepare Benchmark returns (Nifty 50 & Nifty 100)
bench_df = bench_df.sort_values("date")
# Support both long format (index_name, close) and wide format (nifty_50, nifty_100)
if "index_name" in bench_df.columns:
    val_col = "close" if "close" in bench_df.columns else bench_df.select_dtypes(include="number").columns[-1]
    bench_pivot = bench_df.pivot_table(index="date", columns="index_name", values=val_col)
else:
    num_cols = bench_df.select_dtypes(include="number").columns
    bench_pivot = bench_df.set_index("date")[num_cols]

bench_returns = bench_pivot.pct_change()

# Match Nifty 100 and Nifty 50 column names flexibly
n100_col = next((c for c in bench_returns.columns if "100" in c.lower()), bench_returns.columns[0])
n50_col = next((c for c in bench_returns.columns if "50" in c.lower() and "100" not in c.lower()), bench_returns.columns[0])

# Constants
RF_ANNUAL = 0.065  # 6.5% RBI repo rate proxy
RF_DAILY = RF_ANNUAL / 252.0
TRADING_DAYS = 252

# 4. Compute metrics per scheme
metrics = []
alpha_beta_rows = []

for code, grp in nav_df.groupby(scheme_col):
    grp = grp.dropna(subset=["nav"]).sort_values("date").copy()
    rets = grp["daily_return"].dropna()

    if len(rets) < 30:
        continue

    end_date = grp["date"].iloc[-1]
    end_nav = grp["nav"].iloc[-1]

    # CAGR helper
    def calc_cagr(years):
        target_date = end_date - pd.DateOffset(years=years)
        sub = grp[grp["date"] >= target_date]
        if len(sub) < 2:
            return np.nan
        start_nav = sub["nav"].iloc[0]
        actual_years = max((sub["date"].iloc[-1] - sub["date"].iloc[0]).days / 365.25, 0.1)
        if start_nav <= 0:
            return np.nan
        return (end_nav / start_nav) ** (1.0 / actual_years) - 1.0

    cagr_1y = calc_cagr(1)
    cagr_3y = calc_cagr(3)
    cagr_5y = calc_cagr(5)

    # Sharpe Ratio: (Rp - Rf) / Std(Rp) * sqrt(252)
    excess_rets = rets - RF_DAILY
    std_ret = rets.std()
    sharpe = (excess_rets.mean() / std_ret) * np.sqrt(TRADING_DAYS) if std_ret > 0 else np.nan

    # Sortino Ratio: denominator uses only negative return days
    neg_rets = rets[rets < 0]
    downside_std = neg_rets.std()
    sortino = (excess_rets.mean() / downside_std) * np.sqrt(TRADING_DAYS) if downside_std > 0 else np.nan

    # Maximum Drawdown: min(NAV / running_max - 1)
    grp["running_max"] = grp["nav"].cummax()
    grp["drawdown"] = grp["nav"] / grp["running_max"] - 1.0
    max_dd = grp["drawdown"].min()
    trough_idx = grp["drawdown"].idxmin()
    trough_date = grp.loc[trough_idx, "date"].strftime("%Y-%m-%d")
    peak_date = grp.loc[:trough_idx, "nav"].idxmax()
    peak_date_str = grp.loc[peak_date, "date"].strftime("%Y-%m-%d")

    # Alpha & Beta via OLS regression on Nifty 100
    merged = grp[["date", "daily_return"]].merge(
        bench_returns[[n100_col, n50_col]], left_on="date", right_index=True, how="inner"
    ).dropna()

    if len(merged) >= 30:
        slope, intercept, r_val, p_val, std_err = stats.linregress(
            merged[n100_col], merged["daily_return"]
        )
        beta = slope
        alpha = intercept * TRADING_DAYS
        tracking_err = (merged["daily_return"] - merged[n100_col]).std() * np.sqrt(TRADING_DAYS)
    else:
        beta, alpha, r_val, p_val, tracking_err = np.nan, np.nan, np.nan, np.nan, np.nan

    alpha_beta_rows.append({
        scheme_col: code,
        "alpha": round(alpha, 6) if pd.notna(alpha) else np.nan,
        "beta": round(beta, 4) if pd.notna(beta) else np.nan,
        "r_squared": round(r_val ** 2, 4) if pd.notna(r_val) else np.nan,
        "p_value": round(p_val, 6) if pd.notna(p_val) else np.nan,
        "tracking_error": round(tracking_err, 4) if pd.notna(tracking_err) else np.nan,
    })

    metrics.append({
        scheme_col: code,
        "cagr_1y": cagr_1y,
        "cagr_3y": cagr_3y,
        "cagr_5y": cagr_5y,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "alpha": alpha,
        "beta": beta,
        "max_drawdown": max_dd,
        "worst_dd_range": f"{peak_date_str} to {trough_date}",
        "tracking_error": tracking_err,
    })

score_df = pd.DataFrame(metrics)
ab_df = pd.DataFrame(alpha_beta_rows)

# Merge fund names and expense_ratio
if scheme_col in fund_master.columns:
    score_df = score_df.merge(fund_master[[scheme_col, name_col]], on=scheme_col, how="left")
    ab_df = ab_df.merge(fund_master[[scheme_col, name_col]], on=scheme_col, how="left")

if "expense_ratio" in perf_df.columns and scheme_col in perf_df.columns:
    score_df = score_df.merge(perf_df[[scheme_col, "expense_ratio"]], on=scheme_col, how="left")
elif "expense_ratio" in fund_master.columns and scheme_col in fund_master.columns:
    score_df = score_df.merge(fund_master[[scheme_col, "expense_ratio"]], on=scheme_col, how="left")
else:
    score_df["expense_ratio"] = np.nan

# 5. Composite Fund Scorecard (0-100)
# 30% 3yr return + 25% Sharpe + 20% Alpha + 15% expense_ratio (inverse) + 10% max DD (inverse)
score_df["rank_3y"] = score_df["cagr_3y"].rank(pct=True) * 100
score_df["rank_sharpe"] = score_df["sharpe_ratio"].rank(pct=True) * 100
score_df["rank_alpha"] = score_df["alpha"].rank(pct=True) * 100
score_df["rank_exp_inv"] = score_df["expense_ratio"].rank(ascending=False, pct=True) * 100
# Higher (less negative) max_drawdown is better
score_df["rank_dd_inv"] = score_df["max_drawdown"].rank(ascending=True, pct=True) * 100

score_df["composite_score"] = (
    0.30 * score_df["rank_3y"].fillna(0)
    + 0.25 * score_df["rank_sharpe"].fillna(0)
    + 0.20 * score_df["rank_alpha"].fillna(0)
    + 0.15 * score_df["rank_exp_inv"].fillna(0)
    + 0.10 * score_df["rank_dd_inv"].fillna(0)
).round(2)

score_df = score_df.sort_values("composite_score", ascending=False).reset_index(drop=True)
score_df["overall_rank"] = score_df.index + 1

# Export CSV deliverables
score_df.to_csv("fund_scorecard.csv", index=False)
ab_df.to_csv("alpha_beta.csv", index=False)
print("\n[OK] Saved fund_scorecard.csv and alpha_beta.csv")

# 6. Benchmark Comparison Chart (Top 5 funds vs Nifty 50 & Nifty 100 over 3 years)
top5 = score_df.head(5)
cutoff_3y = nav_df["date"].max() - pd.DateOffset(years=3)

plt.figure(figsize=(12, 6))

for _, row in top5.iterrows():
    code = row[scheme_col]
    label = str(row.get(name_col, code))[:30]
    sub = nav_df[(nav_df[scheme_col] == code) & (nav_df["date"] >= cutoff_3y)].sort_values("date")
    if len(sub) > 1:
        norm = (sub["nav"] / sub["nav"].iloc[0]) * 100
        plt.plot(sub["date"], norm, label=label, linewidth=1.8)

# Plot Nifty 50 & Nifty 100 normalized to 100
for bcol, blabel, bstyle in [(n50_col, "Nifty 50", "--"), (n100_col, "Nifty 100", ":")]:
    bsub = bench_pivot[bench_pivot.index >= cutoff_3y][bcol].dropna()
    if len(bsub) > 1:
        bnorm = (bsub / bsub.iloc[0]) * 100
        plt.plot(bsub.index, bnorm, label=blabel, linestyle=bstyle, linewidth=2.2, color="black" if "50" in blabel else "gray")

plt.title("Top 5 Mutual Funds vs Nifty 50 & Nifty 100 (3-Year Normalized Growth, Base = 100)")
plt.xlabel("Date")
plt.ylabel("Indexed Value (Base = 100)")
plt.legend(loc="best", fontsize=8)
plt.grid(True, alpha=0.3)
plt.tight_layout()

chart_path = os.path.join(REPORTS_DIR, "benchmark_comparison.png")
plt.savefig(chart_path, dpi=150)
plt.close()
print(f"[OK] Saved benchmark chart to {chart_path}")