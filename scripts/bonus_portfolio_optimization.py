import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "db" / "bluestock_mf.db"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def load_nav_matrix():
    conn = sqlite3.connect(DB_PATH)
    nav_df = pd.read_sql("SELECT amfi_code, date, nav FROM nav_history", conn)
    fund_df = pd.read_sql("SELECT amfi_code, scheme_name FROM fund_master", conn)
    conn.close()

    nav_df["date"] = pd.to_datetime(nav_df["date"])
    nav_df["nav"] = pd.to_numeric(nav_df["nav"], errors="coerce")
    nav_df = nav_df.dropna(subset=["nav"])

    pivot = nav_df.pivot_table(index="date", columns="amfi_code", values="nav").sort_index()
    # Keep schemes with strong history coverage so covariance is clean
    valid_cols = pivot.columns[pivot.notna().sum() >= max(100, int(len(pivot) * 0.7))]
    pivot = pivot[valid_cols].ffill().dropna()

    # Select up to 10 diverse schemes for a clean optimization & chart
    selected_cols = pivot.columns[:10]
    pivot = pivot[selected_cols]

    name_map = dict(zip(fund_df["amfi_code"].astype(str), fund_df["scheme_name"]))
    pivot.columns = [
        name_map.get(str(c), f"Scheme {c}")[:32] for c in pivot.columns
    ]
    return pivot


def run_monte_carlo(returns, num_sims=1000, horizon_days=252):
    """B3: 1-year Monte Carlo simulation of an equal-weight portfolio."""
    eq_weights = np.ones(returns.shape[1]) / returns.shape[1]
    port_daily = returns.dot(eq_weights)
    mu = port_daily.mean()
    sigma = port_daily.std()

    rng = np.random.default_rng(42)
    sim_paths = np.zeros((horizon_days + 1, num_sims))
    sim_paths[0] = 100000  # Rs. 1,00,000 starting portfolio

    for t in range(1, horizon_days + 1):
        shocks = rng.normal(mu, sigma, num_sims)
        sim_paths[t] = sim_paths[t - 1] * (1 + shocks)

    final_vals = sim_paths[-1]
    p5, p50, p95 = np.percentile(final_vals, [5, 50, 95])

    plt.figure(figsize=(10, 5.5))
    plt.plot(sim_paths[:, :80], color="#4f81bd", alpha=0.18, linewidth=0.8)
    plt.plot(np.median(sim_paths, axis=1), color="#d9534f", linewidth=2.2, label=f"Median (₹{p50:,.0f})")
    plt.plot(np.percentile(sim_paths, 95, axis=1), color="#2ca02c", linestyle="--", linewidth=1.8, label=f"95th Pct (₹{p95:,.0f})")
    plt.plot(np.percentile(sim_paths, 5, axis=1), color="#ff7f0e", linestyle="--", linewidth=1.8, label=f"5th Pct (₹{p5:,.0f})")
    plt.title("B3: 1-Year Monte Carlo Portfolio Simulation (₹1,00,000 Initial Investment)", fontsize=12, fontweight="bold")
    plt.xlabel("Trading Days")
    plt.ylabel("Simulated Portfolio Value (₹)")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()
    out_path = REPORTS_DIR / "bonus_monte_carlo.png"
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"[B3] Saved {out_path} | 5th: ₹{p5:,.0f} | Median: ₹{p50:,.0f} | 95th: ₹{p95:,.0f}")


def run_markowitz(returns, num_portfolios=5000, risk_free_rate=0.065):
    """B4: Markowitz Efficient Frontier & Max Sharpe Ratio portfolio."""
    mean_ret = returns.mean() * 252
    cov_mat = returns.cov() * 252
    n_assets = len(returns.columns)

    rng = np.random.default_rng(42)
    results = np.zeros((3, num_portfolios))
    weights_record = np.zeros((num_portfolios, n_assets))

    for i in range(num_portfolios):
        w = rng.random(n_assets)
        w /= w.sum()
        weights_record[i] = w

        p_ret = float(np.dot(w, mean_ret))
        p_vol = float(np.sqrt(np.dot(w.T, np.dot(cov_mat, w))))
        sharpe = (p_ret - risk_free_rate) / p_vol if p_vol > 0 else 0.0

        results[0, i] = p_vol
        results[1, i] = p_ret
        results[2, i] = sharpe

    max_sharpe_idx = int(np.argmax(results[2]))
    min_vol_idx = int(np.argmin(results[0]))

    opt_weights = pd.DataFrame({
        "scheme_name": returns.columns,
        "max_sharpe_weight_pct": np.round(weights_record[max_sharpe_idx] * 100, 2),
        "min_vol_weight_pct": np.round(weights_record[min_vol_idx] * 100, 2),
        "annualized_return_pct": np.round(mean_ret.values * 100, 2),
        "annualized_volatility_pct": np.round(np.sqrt(np.diag(cov_mat)) * 100, 2),
    }).sort_values("max_sharpe_weight_pct", ascending=False)

    csv_path = REPORTS_DIR / "bonus_optimal_weights.csv"
    opt_weights.to_csv(csv_path, index=False)

    plt.figure(figsize=(10, 5.5))
    sc = plt.scatter(
        results[0] * 100,
        results[1] * 100,
        c=results[2],
        cmap="viridis",
        alpha=0.55,
        s=12,
    )
    plt.colorbar(sc, label="Sharpe Ratio (Rf = 6.5%)")
    plt.scatter(
        results[0, max_sharpe_idx] * 100,
        results[1, max_sharpe_idx] * 100,
        color="red",
        marker="*",
        s=260,
        label=f"Max Sharpe ({results[2, max_sharpe_idx]:.2f})",
    )
    plt.scatter(
        results[0, min_vol_idx] * 100,
        results[1, min_vol_idx] * 100,
        color="blue",
        marker="*",
        s=220,
        label=f"Min Volatility ({results[0, min_vol_idx]*100:.1f}%)",
    )
    plt.title("B4: Markowitz Efficient Frontier (5,000 Simulated Portfolios)", fontsize=12, fontweight="bold")
    plt.xlabel("Annualized Volatility (%)")
    plt.ylabel("Annualized Expected Return (%)")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()
    img_path = REPORTS_DIR / "bonus_efficient_frontier.png"
    plt.savefig(img_path, dpi=150)
    plt.close()
    print(f"[B4] Saved {img_path} and {csv_path}")


if __name__ == "__main__":
    nav_pivot = load_nav_matrix()
    daily_returns = nav_pivot.pct_change().dropna()
    print(f"Loaded {len(daily_returns)} daily return rows across {daily_returns.shape[1]} schemes.")
    run_monte_carlo(daily_returns)
    run_markowitz(daily_returns)
    print("Done! B3 and B4 artifacts generated in reports/.")