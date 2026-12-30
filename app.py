import sqlite3
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Bluestock Mutual Fund Analytics",
    page_icon="📈",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "db" / "bluestock_mf.db"
st.title("Indian Mutual Fund Industry & Portfolio Analytics (2022–2025)")
st.caption("Bluestock Fintech Data Analyst Capstone • Interactive Web App (B2)")

@st.cache_data
def load_tables():
    if DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        tables = pd.read_sql(
            "SELECT name FROM sqlite_master WHERE type='table'", conn
        )["name"].tolist()
        data = {t: pd.read_sql(f"SELECT * FROM {t}", conn) for t in tables}
        conn.close()
        return data

    # Fallback for Streamlit Community Cloud (reads CSVs from data/)
    data_dir = BASE_DIR / "data"
    csv_files = list(data_dir.rglob("*.csv")) if data_dir.exists() else []
    if csv_files:
        return {f.stem: pd.read_csv(f) for f in csv_files}
    return None

tables = load_tables()

if not tables:
    st.warning(
        f"Database not found at `{DB_PATH}`. Run `scripts/day2_load_db.py` first "
        "to populate `bluestock_mf.db` locally."
    )
    st.stop()

st.sidebar.header("Explore Database")
selected_table = st.sidebar.selectbox("Select SQLite table", list(tables.keys()))
df = tables[selected_table]

col1, col2 = st.columns(2)
col1.metric("Active Table", selected_table)
col2.metric("Rows × Columns", f"{df.shape[0]:,} × {df.shape[1]}")

st.dataframe(df.head(100), use_container_width=True)

num_cols = df.select_dtypes(include="number").columns.tolist()
cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

if num_cols and cat_cols:
    st.subheader("Quick Interactive Chart")
    c1, c2 = st.columns(2)
    x_col = c1.selectbox("Category / X-axis", cat_cols)
    y_col = c2.selectbox("Numeric / Y-axis", num_cols)
    fig = px.bar(
        df.groupby(x_col, as_index=False)[y_col].mean().head(20),
        x=x_col,
        y=y_col,
        color_discrete_sequence=["#0D6E6E"],
        title=f"Average {y_col} by {x_col}",
    )
    st.plotly_chart(fig, use_container_width=True)