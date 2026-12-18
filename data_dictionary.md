\# Bluestock Mutual Fund Analytics — Data Dictionary



\## 1. `dim\_fund` (Source: `01\_fund\_master.csv`)

| Column | Data Type | Description |

| :--- | :--- | :--- |

| `amfi\_code` | INTEGER (PK) | Unique AMFI scheme identifier |

| `scheme\_name` | TEXT | Official mutual fund scheme name |

| `amc\_name` | TEXT | Asset Management Company managing the scheme |

| `category` | TEXT | Broad fund category (Equity, Debt, Hybrid) |

| `sub\_category` | TEXT | Fund sub-category |

| `plan\_type` | TEXT | Direct or Regular plan |

| `option\_type` | TEXT | Growth or IDCW option |

| `expense\_ratio` | REAL | Annual fee percentage charged by the fund |

| `launch\_date` | TEXT | Scheme inception date (`YYYY-MM-DD`) |



\## 2. `dim\_date` (Derived Calendar Dimension)

| Column | Data Type | Description |

| :--- | :--- | :--- |

| `date\_key` | TEXT (PK) | ISO date string (`YYYY-MM-DD`) |

| `year` | INTEGER | Calendar year |

| `quarter` | INTEGER | Calendar quarter (1–4) |

| `month` | INTEGER | Calendar month (1–12) |

| `month\_name` | TEXT | Full month name |

| `day` | INTEGER | Day of month |

| `day\_of\_week` | TEXT | Name of the weekday |

| `is\_weekend` | INTEGER | Flag (`1` = Sat/Sun, `0` = Weekday) |



\## 3. `fact\_nav` (Source: `02\_nav\_history.csv`)

| Column | Data Type | Description |

| :--- | :--- | :--- |

| `nav\_id` | INTEGER (PK) | Surrogate primary key |

| `amfi\_code` | INTEGER (FK) | References `dim\_fund.amfi\_code` |

| `date` | TEXT (FK) | Valuation date (`YYYY-MM-DD`) |

| `nav` | REAL | Net Asset Value per unit (> 0; forward-filled for holidays/weekends) |



\## 4. `fact\_transactions` (Source: `08\_investor\_transactions.csv`)

| Column | Data Type | Description |

| :--- | :--- | :--- |

| `transaction\_id` | TEXT (PK) | Unique transaction reference |

| `amfi\_code` | INTEGER (FK) | References `dim\_fund.amfi\_code` |

| `investor\_id` | TEXT | Unique investor identifier |

| `transaction\_date` | TEXT (FK) | Standardized transaction date (`YYYY-MM-DD`) |

| `transaction\_type` | TEXT | Standardized enum: `SIP`, `Lumpsum`, `Redemption` |

| `amount` | REAL | Transaction amount in INR (> 0) |

| `state` | TEXT | Investor state for geographic analysis |

| `kyc\_status` | TEXT | Validated enum: `Verified`, `Pending`, `Rejected`, `Not Verified` |



\## 5. `fact\_performance` (Source: `07\_scheme\_performance.csv`)

| Column | Data Type | Description |

| :--- | :--- | :--- |

| `performance\_id` | INTEGER (PK) | Surrogate primary key |

| `amfi\_code` | INTEGER (FK) | References `dim\_fund.amfi\_code` |

| `return\_1y` / `3y` / `5y` | REAL | Numeric annualized return percentages |

| `expense\_ratio` | REAL | Annual expense ratio (expected range: 0.1%–2.5%) |

| `expense\_ratio\_valid` | BOOLEAN | Validation flag for expense ratio range |

| `sharpe\_ratio` | REAL | Risk-adjusted return metric |

| `alpha` / `beta` | REAL | Excess return and benchmark sensitivity |



\## 6. `fact\_aum` (Source: `03\_aum\_by\_fund\_house.csv`)

| Column | Data Type | Description |

| :--- | :--- | :--- |

| `aum\_id` | INTEGER (PK) | Surrogate primary key |

| `amfi\_code` | INTEGER (FK) | References `dim\_fund.amfi\_code` |

| `date` | TEXT (FK) | Reporting date (`YYYY-MM-DD`) |

| `aum\_crore` | REAL | Assets Under Management in INR Crores |

