import os
import pandas as pd

DATA_DIR = "data/raw"
REPORT_PATH = "reports/day1_data_quality_summary.md"
os.makedirs("reports", exist_ok=True)

EXPECTED_CSVS = [
    "01_fund_master.csv",
    "02_nav_history.csv",
    "03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv",
    "05_category_inflows.csv",
    "06_industry_folio_count.csv",
    "07_scheme_performance.csv",
    "08_investor_transactions.csv",
    "09_portfolio_holdings.csv",
    "10_benchmark_indices.csv",
]

def main():
    print("=== 1. Loading All 10 Official CSV Datasets ===")
    datasets = {}
    missing_files = []
    anomalies = []

    for fname in EXPECTED_CSVS:
        path = os.path.join(DATA_DIR, fname)
        if not os.path.exists(path):
            missing_files.append(fname)
            print(f"\n[MISSING] {fname}")
            continue

        df = pd.read_csv(path)
        datasets[fname] = df
        nulls = int(df.isna().sum().sum())
        dups = int(df.duplicated().sum())

        print(f"\n--- {fname} ---")
        print("Shape:", df.shape)
        print("Dtypes:\n", df.dtypes)
        print("Head:\n", df.head(3))

        if nulls > 0 or dups > 0:
            anomalies.append(f"- `{fname}`: {nulls} nulls, {dups} duplicates")

    # 2. Explore 01_fund_master.csv
    if "01_fund_master.csv" in datasets:
        fm = datasets["01_fund_master.csv"]
        print("\n=== 2. Exploring Fund Master ===")
        for col in ["fund_house", "category", "sub_category", "risk_category", "risk_grade"]:
            if col in fm.columns:
                print(f"\nUnique {col} ({fm[col].nunique()}):")
                print(fm[col].unique())

    # 3. Validate AMFI codes
    fm_codes, nh_codes, missing_in_nav = set(), set(), set()
    if "01_fund_master.csv" in datasets and "02_nav_history.csv" in datasets:
        fm = datasets["01_fund_master.csv"]
        nh = datasets["02_nav_history.csv"]
        print("\n=== 3. AMFI Code Validation ===")
        fm_codes = set(fm["amfi_code"].dropna().astype(str))
        nh_codes = set(nh["amfi_code"].dropna().astype(str))
        missing_in_nav = fm_codes - nh_codes

        print(f"AMFI codes in 01_fund_master: {len(fm_codes)}")
        print(f"AMFI codes in 02_nav_history: {len(nh_codes)}")
        print(f"Missing in nav_history: {len(missing_in_nav)}")

    # 4. Write Data Quality Report
    lines = [
        "# Day 1 Data Quality Summary",
        "",
        f"- **Official datasets loaded:** {len(datasets)} / {len(EXPECTED_CSVS)}",
        f"- **Missing files:** {', '.join(missing_files) if missing_files else 'None'}",
        f"- **Unique AMFI codes in `01_fund_master.csv`:** {len(fm_codes)}",
        f"- **Unique AMFI codes in `02_nav_history.csv`:** {len(nh_codes)}",
        f"- **Missing AMFI codes in NAV history:** {len(missing_in_nav)}",
        "",
        "## Anomalies & Notes",
    ]
    if anomalies:
        lines.extend(anomalies)
    else:
        lines.append("- No nulls or duplicate rows detected in loaded CSVs.")
    lines.append("- Date columns will be parsed to `datetime64` in Day 2 cleaning.")

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"\nSaved data quality summary to {REPORT_PATH}")

if __name__ == "__main__":
    main()