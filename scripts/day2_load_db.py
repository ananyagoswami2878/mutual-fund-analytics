import os
import glob
import pandas as pd
from sqlalchemy import create_engine, text

PROCESSED_DIR = os.path.join("data", "processed")
DB_PATH = os.path.join("db", "bluestock_mf.db")
os.makedirs("db", exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}")

def resolve_table_name(filename: str) -> str:
    name = filename.lower().replace(".csv", "")
    parts = name.split("_", 1)
    if parts[0].isdigit() and len(parts) > 1:
        name = parts[1]
    return name

csv_files = sorted(glob.glob(os.path.join(PROCESSED_DIR, "*.csv")))

print("=== Loading Cleaned CSVs into SQLite ===")
with engine.begin() as conn:
    for filepath in csv_files:
        filename = os.path.basename(filepath)
        table_name = resolve_table_name(filename)
        df = pd.read_csv(filepath)
        csv_count = len(df)

        df.to_sql(table_name, con=conn, if_exists="replace", index=False)

        db_count = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).scalar()
        status = "MATCH" if csv_count == db_count else "MISMATCH"
        print(f"[{status}] {filename} -> '{table_name}' (CSV: {csv_count}, DB: {db_count})")

print(f"\nSQLite database ready at: {DB_PATH}")