# Day 1 Data Quality Summary

- **Official datasets loaded:** 10 / 10
- **Missing files:** None
- **Unique AMFI codes in `01_fund_master.csv`:** 40
- **Unique AMFI codes in `02_nav_history.csv`:** 40
- **Missing AMFI codes in NAV history:** 0

## Anomalies & Notes
- `04_monthly_sip_inflows.csv`: 12 nulls, 0 duplicates
- Date columns will be parsed to `datetime64` in Day 2 cleaning.