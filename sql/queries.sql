-- 1. Top 5 funds by AUM
SELECT f.scheme_name, a.amfi_code, MAX(a.aum_crore) AS max_aum_crore
FROM aum_by_fund_house a
JOIN fund_master f ON a.amfi_code = f.amfi_code
GROUP BY a.amfi_code, f.scheme_name
ORDER BY max_aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month
SELECT strftime('%Y-%m', date) AS month,
       amfi_code,
       ROUND(AVG(nav), 4) AS avg_nav
FROM nav_history
GROUP BY month, amfi_code
ORDER BY amfi_code, month;

-- 3. SIP YoY growth
WITH sip_yearly AS (
    SELECT strftime('%Y', transaction_date) AS yr,
           SUM(amount) AS total_sip
    FROM investor_transactions
    WHERE transaction_type = 'SIP'
    GROUP BY yr
)
SELECT yr,
       ROUND(total_sip, 2) AS total_sip,
       ROUND(LAG(total_sip) OVER (ORDER BY yr), 2) AS prev_year_sip,
       ROUND(
           (total_sip - LAG(total_sip) OVER (ORDER BY yr)) * 100.0
           / NULLIF(LAG(total_sip) OVER (ORDER BY yr), 0),
           2
       ) AS yoy_growth_pct
FROM sip_yearly
ORDER BY yr;

-- 4. Transactions by state
SELECT state,
       COUNT(*) AS total_transactions,
       ROUND(SUM(amount), 2) AS total_amount
FROM investor_transactions
GROUP BY state
ORDER BY total_amount DESC;

-- 5. Funds with expense_ratio < 1%
SELECT amfi_code, scheme_name, expense_ratio
FROM scheme_performance
WHERE expense_ratio < 1.0
ORDER BY expense_ratio ASC;

-- 6. Transaction type breakdown (SIP vs Lumpsum vs Redemption)
SELECT transaction_type,
       COUNT(*) AS txn_count,
       ROUND(SUM(amount), 2) AS total_amount,
       ROUND(AVG(amount), 2) AS avg_amount
FROM investor_transactions
GROUP BY transaction_type;

-- 7. Top 5 schemes by 3-year return
SELECT amfi_code, return_1y, return_3y, return_5y
FROM scheme_performance
ORDER BY return_3y DESC
LIMIT 5;

-- 8. KYC status distribution
SELECT kyc_status,
       COUNT(*) AS txn_count,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_share
FROM investor_transactions
GROUP BY kyc_status;

-- 9. Highest & lowest NAV recorded per scheme
SELECT amfi_code,
       MIN(nav) AS min_nav,
       MAX(nav) AS max_nav,
       ROUND(MAX(nav) - MIN(nav), 4) AS nav_range
FROM nav_history
GROUP BY amfi_code
ORDER BY nav_range DESC;

-- 10. Monthly net inflow (SIP + Lumpsum - Redemption)
SELECT strftime('%Y-%m', transaction_date) AS month,
       ROUND(SUM(CASE WHEN transaction_type IN ('SIP', 'Lumpsum') THEN amount ELSE -amount END), 2) AS net_inflow
FROM investor_transactions
GROUP BY month
ORDER BY month;