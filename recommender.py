import os
import pandas as pd

def recommend_funds(risk_appetite: str, top_n: int = 3):
    risk_input = risk_appetite.strip().title()
    if risk_input not in {"Low", "Moderate", "High"}:
        raise ValueError("Risk appetite must be one of: Low, Moderate, High")

    score_df = pd.read_csv("fund_scorecard.csv")
    fund_master = pd.read_csv(os.path.join("data", "processed", "01_fund_master.csv"))

    scheme_col = "amfi_code" if "amfi_code" in score_df.columns else score_df.columns[0]
    name_col = "scheme_name" if "scheme_name" in fund_master.columns else fund_master.columns[1]

    # Attach risk_grade if present in fund_master, else assign from max_drawdown / category
    if "risk_grade" in fund_master.columns and "risk_grade" not in score_df.columns:
        df = score_df.merge(fund_master[[scheme_col, "risk_grade"]], on=scheme_col, how="left")
    else:
        df = score_df.copy()

    if "risk_grade" not in df.columns or df["risk_grade"].isna().all():
        # Fallback tiering based on max_drawdown percentiles (least negative = Low risk)
        q1, q2 = df["max_drawdown"].quantile([0.33, 0.66])
        def map_risk(dd):
            if dd >= q2:
                return "Low"
            elif dd >= q1:
                return "Moderate"
            return "High"
        df["risk_grade"] = df["max_drawdown"].apply(map_risk)

    filtered = df[df["risk_grade"].astype(str).str.contains(risk_input, case=False, na=False)]
    if filtered.empty:
        filtered = df

    top = filtered.sort_values("sharpe_ratio", ascending=False).head(top_n)
    cols = [c for c in [scheme_col, name_col, "risk_grade", "sharpe_ratio", "cagr_3y", "composite_score"] if c in top.columns]
    print(f"\n=== Top {top_n} Recommended Funds for {risk_input} Risk Appetite ===")
    print(top[cols].to_string(index=False))
    return top[cols]

if __name__ == "__main__":
    user_risk = input("Enter risk appetite (Low / Moderate / High): ")
    recommend_funds(user_risk)