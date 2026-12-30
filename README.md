Mutual Fund Analytics Capstone (`mutual-fund-analytics`)

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://mutual-fund-analytics-qzye4eniemwzapr79qp76a.streamlit.app/)

**Live B2 Interactive Web App:** [Indian Mutual Fund Analytics Dashboard](https://mutual-fund-analytics-qzye4eniemwzapr79qp76a.streamlit.app/)

End-to-end mutual fund analytics pipeline, SQLite database, quantitative risk modeling, and interactive 4-page Power BI dashboard analyzing the Indian Mutual Fund industry (2022–2025) across 10 datasets and 40 schemes.



\## Key Metrics

\- \*\*Total Industry AUM:\*\* ₹62.74 Lakh Crore

\- \*\*Peak Monthly SIP Inflow:\*\* ₹31,002 Crore

\- \*\*Total Investor Folios:\*\* 2.612 Crore

\- \*\*Schemes Analyzed:\*\* 40 Equity \& Debt schemes

\- \*\*Investor Base:\*\* 5,000 investors | ₹4 Billion total volume | ₹107.44K average transaction



\## Repository Structure

```text

bluestock\_mf\_capstone/

├── data/                  # Raw \& processed datasets (SQLite .db ignored via .gitignore)

├── scripts/

│   ├── data\_ingestion.py

│   ├── live\_nav\_fetch.py

│   ├── day2\_clean\_data.py

│   ├── day2\_load\_db.py

│   ├── day3\_performance\_analytics.py

│   ├── day4\_eda\_analysis.py

│   └── day5\_advanced\_analytics.py

├── sql/

│   ├── schema.sql

│   └── queries.sql

├── notebooks/

│   ├── EDA\_Analysis.ipynb

│   ├── Performance\_Analytics.ipynb

│   └── Advanced\_Analytics.ipynb

├── dashboard/

│   └── bluestockDASHBOARD.pbix

├── reports/

│   ├── DASHBOARD.pdf

│   ├── Final\_Report.pdf

│   ├── Presentation.pptx

│   ├── benchmark\_comparison.png

│   ├── rolling\_sharpe\_chart.png

│   └── eda\_charts/

├── .gitignore

└── README.md

