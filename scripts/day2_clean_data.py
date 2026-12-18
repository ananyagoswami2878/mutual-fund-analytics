import os
import glob
import pandas as pd

RAW_DIR = os.path.join("data", "raw")
PROCESSED_DIR = os.path.join("data", "processed")
os.makedirs(PROCESSED_DIR, exist_ok=True)

csv_files = glob.glob(os.path.join(RAW_DIR, "*.csv"))
if not csv_files:
    raise FileNotFoundError(f"No CSV files found in {RAW_DIR}")

for filepath in sorted(csv_files):
    filename = os.path.basename(filepath)
    df = pd.read_csv(filepath)
    initial_rows = len(df)

    # Standardize column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # 1. Clean nav_history.csv
    if "nav_history" in filename.lower():
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
        if "amfi_code" in df.columns and "date" in df.columns:
            df = df.sort_values(by=["amfi_code", "date"])
        if "nav" in df.columns:
            df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
            if "amfi_code" in df.columns:
                df["nav"] = df.groupby("amfi_code")["nav"].ffill()
            else:
                df["nav"] = df["nav"].ffill()
            df = df[df["nav"] > 0]
        subset_cols = [c for c in ["amfi_code", "date"] if c in df.columns]
        if subset_cols:
            df = df.drop_duplicates(subset=subset_cols, keep="last")

    # 2. Clean investor_transactions.csv
    elif "investor_transactions" in filename.lower() or "transactions" in filename.lower():
        if "transaction_type" in df.columns:
            tx_map = {
                "sip": "SIP",
                "systematic investment plan": "SIP",
                "lumpsum": "Lumpsum",
                "lump sum": "Lumpsum",
                "purchase": "Lumpsum",
                "redemption": "Redemption",
                "redeem": "Redemption",
                "sell": "Redemption",
            }
            df["transaction_type"] = (
                df["transaction_type"]
                .astype(str)
                .str.strip()
                .str.lower()
                .map(tx_map)
                .fillna(df["transaction_type"].astype(str).str.strip().str.title())
            )
        if "amount" in df.columns:
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
            df = df[df["amount"] > 0]
        for col in df.columns:
            if "date" in col:
                df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d")
        if "kyc_status" in df.columns:
            valid_kyc = {"Verified", "Pending", "Rejected", "Not Verified"}
            df["kyc_status"] = df["kyc_status"].astype(str).str.strip().str.title()
            df["kyc_status"] = df["kyc_status"].apply(
                lambda x: x if x in valid_kyc else "Pending"
            )
        df = df.drop_duplicates()

    # 3. Clean scheme_performance.csv
    elif "scheme_performance" in filename.lower() or "performance" in filename.lower():
        return_cols = [c for c in df.columns if "return" in c or "cagr" in c]
        for col in return_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[f"{col}_anomaly_flag"] = (df[col] < -90) | (df[col] > 200)
        if "expense_ratio" in df.columns:
            df["expense_ratio"] = pd.to_numeric(df["expense_ratio"], errors="coerce")
            df["expense_ratio_valid"] = df["expense_ratio"].between(0.1, 2.5)
        df = df.drop_duplicates()

    # 4. General cleanup for the remaining CSVs
    else:
        for col in df.columns:
            if "date" in col:
                parsed = pd.to_datetime(df[col], errors="coerce")
                if parsed.notna().sum() > 0:
                    df[col] = parsed.dt.strftime("%Y-%m-%d")
        df = df.drop_duplicates()

    out_path = os.path.join(PROCESSED_DIR, filename)
    df.to_csv(out_path, index=False)
    print(f"[OK] {filename}: {initial_rows} -> {len(df)} rows saved")