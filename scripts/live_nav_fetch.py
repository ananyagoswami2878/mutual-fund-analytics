import os
import requests
import pandas as pd

os.makedirs("data/raw", exist_ok=True)

SCHEMES = {
    "HDFC_Top_100_Direct": 125497,
    "SBI_Bluechip": 119551,
    "ICICI_Bluechip": 120503,
    "Nippon_Large_Cap": 118632,
    "Axis_Bluechip": 119092,
    "Kotak_Bluechip": 120841,
}

def main():
    print("=== Fetching Live NAV Data from mfapi.in ===")
    for name, code in SCHEMES.items():
        url = f"https://api.mfapi.in/mf/{code}"
        print(f"Fetching {name} ({code})...")
        try:
            r = requests.get(url, timeout=20)
            r.raise_for_status()
            payload = r.json()
            meta = payload.get("meta", {})
            df = pd.DataFrame(payload.get("data", []))
            df["scheme_code"] = code
            df["scheme_name"] = meta.get("scheme_name", name)
            df["fund_house"] = meta.get("fund_house", "")
            df["scheme_category"] = meta.get("scheme_category", "")
            out = f"data/raw/live_nav_{code}_{name}.csv"
            df.to_csv(out, index=False)
            print(f"  -> Saved {len(df)} rows to {out}")
        except Exception as e:
            print(f"  -> Error for {name} ({code}): {e}")

if __name__ == "__main__":
    main()