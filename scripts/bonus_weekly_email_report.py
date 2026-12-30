import sqlite3
from datetime import datetime
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "db" / "bluestock_mf.db"
REPORTS_DIR = BASE_DIR / "reports"
WEIGHTS_CSV = REPORTS_DIR / "bonus_optimal_weights.csv"
OUT_HTML = REPORTS_DIR / "weekly_email_report.html"


def build_report():
    conn = sqlite3.connect(DB_PATH)
    nav_count = pd.read_sql("SELECT COUNT(*) AS cnt FROM nav_history", conn)["cnt"].iloc[0]
    fund_count = pd.read_sql("SELECT COUNT(*) AS cnt FROM fund_master", conn)["cnt"].iloc[0]
    latest_date = pd.read_sql("SELECT MAX(date) AS d FROM nav_history", conn)["d"].iloc[0]
    conn.close()

    weights_html = ""
    if WEIGHTS_CSV.exists():
        w_df = pd.read_csv(WEIGHTS_CSV).head(5)
        rows = "".join(
            f"<tr>"
            f"<td style='padding:8px;border-bottom:1px solid #e5e7eb;'>{r['scheme_name']}</td>"
            f"<td style='padding:8px;border-bottom:1px solid #e5e7eb;text-align:right;'>{r['max_sharpe_weight_pct']:.2f}%</td>"
            f"<td style='padding:8px;border-bottom:1px solid #e5e7eb;text-align:right;'>{r['annualized_return_pct']:.2f}%</td>"
            f"<td style='padding:8px;border-bottom:1px solid #e5e7eb;text-align:right;'>{r['annualized_volatility_pct']:.2f}%</td>"
            f"</tr>"
            for _, r in w_df.iterrows()
        )
        weights_html = f"""
        <h3 style="color:#1e293b;margin-top:24px;">Top 5 Optimal Portfolio Allocations (Max Sharpe)</h3>
        <table style="width:100%;border-collapse:collapse;font-size:14px;">
          <thead>
            <tr style="background:#f1f5f9;color:#334155;">
              <th style="padding:8px;text-align:left;">Scheme</th>
              <th style="padding:8px;text-align:right;">Weight</th>
              <th style="padding:8px;text-align:right;">Exp. Return</th>
              <th style="padding:8px;text-align:right;">Volatility</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
        """

    generated_on = datetime.now().strftime("%Y-%m-%d %H:%M IST")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Weekly Mutual Fund Analytics Digest</title>
</head>
<body style="font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;margin:0;padding:24px;color:#0f172a;">
  <div style="max-width:680px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;">
    <div style="background:#0f172a;color:#ffffff;padding:20px 24px;">
      <h2 style="margin:0;font-size:20px;">Indian Mutual Fund Analytics — Weekly Digest</h2>
      <p style="margin:6px 0 0;color:#cbd5e1;font-size:13px;">Bluestock Fintech Capstone • Automated Report (B5) • Generated {generated_on}</p>
    </div>
    <div style="padding:24px;">
      <div style="display:flex;gap:12px;margin-bottom:20px;">
        <div style="flex:1;background:#f1f5f9;padding:12px;border-radius:8px;text-align:center;">
          <div style="font-size:12px;color:#475569;">Tracked Schemes</div>
          <div style="font-size:22px;font-weight:bold;color:#0f172a;">{fund_count:,}</div>
        </div>
        <div style="flex:1;background:#f1f5f9;padding:12px;border-radius:8px;text-align:center;">
          <div style="font-size:12px;color:#475569;">Total NAV Records</div>
          <div style="font-size:22px;font-weight:bold;color:#0f172a;">{nav_count:,}</div>
        </div>
        <div style="flex:1;background:#f1f5f9;padding:12px;border-radius:8px;text-align:center;">
          <div style="font-size:12px;color:#475569;">Latest NAV Date</div>
          <div style="font-size:18px;font-weight:bold;color:#0f172a;margin-top:4px;">{latest_date}</div>
        </div>
      </div>

      {weights_html}

      <p style="margin-top:24px;font-size:13px;color:#475569;">
        Interactive Dashboard: <a href="https://mutual-fund-analytics-qzye4eniemwzapr79qp76a.streamlit.app/" style="color:#2563eb;">Open Streamlit Web App (B2)</a><br>
        Repository: <a href="https://github.com/ananyagoswami2878/mutual-fund-analytics" style="color:#2563eb;">ananyagoswami2878/mutual-fund-analytics</a>
      </p>
    </div>
  </div>
</body>
</html>
"""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"[B5] Saved {OUT_HTML}")


if __name__ == "__main__":
    build_report()