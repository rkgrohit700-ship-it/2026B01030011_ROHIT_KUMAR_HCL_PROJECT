-- ============================================================================
-- 04_powerbi_views.sql
-- Analytical Views for Power BI Dashboard (Flagged Transactions, Rule KPIs,
-- Hourly / Midnight Pattern, and Merchant Category Drill-Down).
-- ============================================================================

-- 1. Transaction-level view with all rule flags and risk classifications
CREATE OR REPLACE VIEW vw_flagged_transactions AS
WITH iqr_stats AS (
    SELECT
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY amt) AS q1,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY amt) AS q3
    FROM fact_transactions
),
base AS (
    SELECT
        f.trans_key,
        f.trans_num,
        f.cc_num,
        c.first_name || ' ' || c.last_name AS cardholder_name,
        c.gender,
        c.city,
        c.state_code,
        m.merchant_name,
        m.category,
        d.full_date AS trans_date,
        d.year_num,
        d.month_num,
        d.month_name,
        d.day_of_week,
        f.trans_dt,
        f.trans_hour,
        f.amt,
        f.amt_band,
        f.age_at_txn,
        f.age_group,
        f.distance_km,
        f.amt_imputed,
        f.amt_outlier,
        f.is_fraud,
        CASE WHEN f.amt > (i.q3 + 3 * (i.q3 - i.q1)) THEN 1 ELSE 0 END AS high_amount_flag,
        CASE WHEN f.trans_hour IN (22, 23, 0, 1, 2, 3) THEN 1 ELSE 0 END AS night_flag,
        COUNT(*) OVER (
            PARTITION BY f.cc_num
            ORDER BY f.trans_dt
            RANGE BETWEEN INTERVAL '24' HOUR PRECEDING AND CURRENT ROW
        ) AS velocity_24h,
        CASE WHEN f.distance_km > 100 THEN 1 ELSE 0 END AS distance_flag
    FROM fact_transactions f
    JOIN dim_cardholder c ON c.cardholder_key = f.cardholder_key
    JOIN dim_merchant   m ON m.merchant_key   = f.merchant_key
    JOIN dim_date       d ON d.date_key       = f.date_key
    CROSS JOIN iqr_stats i
)
SELECT
    b.*,
    CASE WHEN b.velocity_24h >= 3 THEN 1 ELSE 0 END AS velocity_flag,
    (b.high_amount_flag + b.night_flag + CASE WHEN b.velocity_24h >= 3 THEN 1 ELSE 0 END) AS risk_score,
    CASE (b.high_amount_flag + b.night_flag + CASE WHEN b.velocity_24h >= 3 THEN 1 ELSE 0 END)
        WHEN 0 THEN 'Low Risk'
        WHEN 1 THEN 'Medium Risk'
        WHEN 2 THEN 'High Risk'
        ELSE 'Very High Risk'
    END AS risk_category,
    CASE WHEN (b.high_amount_flag + b.night_flag + CASE WHEN b.velocity_24h >= 3 THEN 1 ELSE 0 END) >= 2
         THEN 1 ELSE 0 END AS fraud_flag,
    CASE
        WHEN (b.high_amount_flag + b.night_flag + CASE WHEN b.velocity_24h >= 3 THEN 1 ELSE 0 END) >= 2 AND b.is_fraud = 1 THEN 'True Positive'
        WHEN (b.high_amount_flag + b.night_flag + CASE WHEN b.velocity_24h >= 3 THEN 1 ELSE 0 END) >= 2 AND b.is_fraud = 0 THEN 'False Positive'
        WHEN (b.high_amount_flag + b.night_flag + CASE WHEN b.velocity_24h >= 3 THEN 1 ELSE 0 END) <  2 AND b.is_fraud = 1 THEN 'False Negative'
        ELSE 'True Negative'
    END AS detection_outcome
FROM base b;

-- 2. Rule comparison summary view for KPI cards and bar charts
CREATE OR REPLACE VIEW vw_rule_performance AS
WITH unpivoted AS (
    SELECT 'High Amount (IQR)'    AS rule_name, high_amount_flag AS pred, is_fraud FROM vw_flagged_transactions
    UNION ALL
    SELECT 'Night Window (22-03)', night_flag, is_fraud FROM vw_flagged_transactions
    UNION ALL
    SELECT 'Velocity (>=3 / 24h)', velocity_flag, is_fraud FROM vw_flagged_transactions
    UNION ALL
    SELECT 'Geo Distance (>100 km)', distance_flag, is_fraud FROM vw_flagged_transactions
    UNION ALL
    SELECT 'Combined Model (3-Rule >=2)', fraud_flag, is_fraud FROM vw_flagged_transactions
)
SELECT
    rule_name,
    SUM(pred) AS flagged_count,
    SUM(CASE WHEN pred = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) AS tp,
    SUM(CASE WHEN pred = 1 AND is_fraud = 0 THEN 1 ELSE 0 END) AS fp,
    SUM(CASE WHEN pred = 0 AND is_fraud = 1 THEN 1 ELSE 0 END) AS fn,
    ROUND(SUM(CASE WHEN pred = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(SUM(pred), 0), 2) AS precision_pct,
    ROUND(SUM(CASE WHEN pred = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / NULLIF(SUM(is_fraud), 0), 2) AS recall_pct
FROM unpivoted
GROUP BY rule_name;

-- 3. Hourly pattern view (for Midnight / Late-Night spike visual)
CREATE OR REPLACE VIEW vw_hourly_fraud_risk AS
SELECT
    trans_hour,
    CASE WHEN trans_hour IN (22, 23, 0, 1, 2, 3) THEN 'Night (22:00-03:59)' ELSE 'Day (04:00-21:59)' END AS time_band,
    COUNT(*) AS total_txns,
    SUM(is_fraud) AS labelled_fraud_txns,
    SUM(fraud_flag) AS flagged_txns,
    ROUND(AVG(is_fraud) * 100, 2) AS labelled_fraud_rate_pct,
    ROUND(AVG(amt), 2) AS avg_amt
FROM vw_flagged_transactions
GROUP BY trans_hour, CASE WHEN trans_hour IN (22, 23, 0, 1, 2, 3) THEN 'Night (22:00-03:59)' ELSE 'Day (04:00-21:59)' END;

-- 4. Merchant & category drill-down view
CREATE OR REPLACE VIEW vw_merchant_risk_summary AS
SELECT
    category,
    merchant_name,
    COUNT(*) AS total_txns,
    ROUND(SUM(amt), 2) AS total_spend,
    SUM(is_fraud) AS labelled_fraud_txns,
    SUM(fraud_flag) AS flagged_txns,
    ROUND(AVG(is_fraud) * 100, 2) AS fraud_rate_pct,
    ROUND(AVG(distance_km), 2) AS avg_distance_km
FROM vw_flagged_transactions
GROUP BY category, merchant_name;
