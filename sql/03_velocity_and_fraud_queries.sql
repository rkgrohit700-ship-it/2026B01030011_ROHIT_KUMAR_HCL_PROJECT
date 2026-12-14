-- ============================================================================
-- 03_velocity_and_fraud_queries.sql
-- Oracle SQL Analytics: Window Functions for Velocity Checks, Midnight Edge Case,
-- Outlier Thresholds, and Precision/Recall vs Labelled Fraud (is_fraud).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Query 1: Class Imbalance & Midnight Edge Case Audit
-- Note: Night window (22:00 to 03:59) crosses midnight, so hour BETWEEN 22 AND 3
--       would return zero rows. We use IN (22, 23, 0, 1, 2, 3) or >= 22 OR <= 3.
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*)                                                  AS total_txns,
    SUM(is_fraud)                                             AS fraud_txns,
    ROUND(AVG(is_fraud) * 100, 3)                             AS fraud_rate_pct,
    SUM(CASE WHEN trans_hour = 0 THEN 1 ELSE 0 END)           AS midnight_hr0_txns,
    SUM(CASE WHEN trans_hour = 0 THEN is_fraud ELSE 0 END)    AS midnight_hr0_frauds,
    ROUND(
        AVG(CASE WHEN trans_hour = 0 THEN is_fraud END) * 100, 2
    )                                                         AS midnight_hr0_fraud_pct,
    ROUND(
        AVG(CASE WHEN trans_hour >= 22 OR trans_hour <= 3 THEN is_fraud END) * 100, 2
    )                                                         AS night_window_fraud_pct,
    ROUND(
        AVG(CASE WHEN trans_hour BETWEEN 4 AND 21 THEN is_fraud END) * 100, 2
    )                                                         AS day_window_fraud_pct
FROM fact_transactions;

-- ----------------------------------------------------------------------------
-- Query 2: Hourly Fraud Profile (reveals 00:00-03:59 spike + 12:00 & 18:00 peaks)
-- ----------------------------------------------------------------------------
SELECT
    trans_hour,
    COUNT(*)                                AS total_txns,
    SUM(is_fraud)                           AS fraud_txns,
    ROUND(AVG(is_fraud) * 100, 2)           AS fraud_rate_pct,
    ROUND(AVG(amt), 2)                      AS avg_amount,
    ROUND(AVG(distance_km), 2)              AS avg_distance_km
FROM fact_transactions
GROUP BY trans_hour
ORDER BY trans_hour;

-- ----------------------------------------------------------------------------
-- Query 3: Oracle Window Functions for Rolling Velocity & Inter-Swipe Gap
-- Calculates per-card:
--   - velocity_24h: transactions in trailing 24 hours (RANGE INTERVAL)
--   - spend_24h:    cumulative spend in trailing 24 hours
--   - mins_since_prev_txn: gap from previous swipe using LAG()
-- ----------------------------------------------------------------------------
WITH velocity_scored AS (
    SELECT
        f.trans_key,
        f.trans_num,
        f.cc_num,
        f.trans_dt,
        f.amt,
        f.distance_km,
        f.is_fraud,
        COUNT(*) OVER (
            PARTITION BY f.cc_num
            ORDER BY f.trans_dt
            RANGE BETWEEN INTERVAL '24' HOUR PRECEDING AND CURRENT ROW
        ) AS velocity_24h,
        SUM(f.amt) OVER (
            PARTITION BY f.cc_num
            ORDER BY f.trans_dt
            RANGE BETWEEN INTERVAL '24' HOUR PRECEDING AND CURRENT ROW
        ) AS spend_24h,
        ROUND(
            (CAST(f.trans_dt AS DATE) - CAST(
                LAG(f.trans_dt) OVER (PARTITION BY f.cc_num ORDER BY f.trans_dt) AS DATE
            )) * 1440, 2
        ) AS mins_since_prev_txn
    FROM fact_transactions f
)
SELECT
    trans_num,
    cc_num,
    trans_dt,
    amt,
    velocity_24h,
    ROUND(spend_24h, 2) AS spend_24h,
    mins_since_prev_txn,
    is_fraud
FROM velocity_scored
WHERE velocity_24h >= 3
ORDER BY velocity_24h DESC, trans_dt DESC
FETCH FIRST 25 ROWS ONLY;

-- ----------------------------------------------------------------------------
-- Query 4: Full Rule-Based Engine in Oracle SQL (IQR Fence + Night + Velocity + Distance)
-- Compares flagged counts vs labelled fraud with Precision, Recall, and F1.
-- ----------------------------------------------------------------------------
WITH iqr_stats AS (
    SELECT
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY amt) AS q1,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY amt) AS q3
    FROM fact_transactions
),
scored_txns AS (
    SELECT
        f.trans_num,
        f.cc_num,
        f.trans_dt,
        f.amt,
        f.distance_km,
        f.is_fraud,
        CASE WHEN f.amt > (i.q3 + 3 * (i.q3 - i.q1)) THEN 1 ELSE 0 END AS high_amount_flag,
        CASE WHEN f.trans_hour IN (22, 23, 0, 1, 2, 3) THEN 1 ELSE 0 END AS night_flag,
        CASE WHEN COUNT(*) OVER (
                PARTITION BY f.cc_num
                ORDER BY f.trans_dt
                RANGE BETWEEN INTERVAL '24' HOUR PRECEDING AND CURRENT ROW
             ) >= 3 THEN 1 ELSE 0 END AS velocity_flag,
        CASE WHEN f.distance_km > 100 THEN 1 ELSE 0 END AS distance_flag
    FROM fact_transactions f
    CROSS JOIN iqr_stats i
),
combined AS (
    SELECT
        s.*,
        (high_amount_flag + night_flag + velocity_flag) AS baseline_risk_score,
        CASE WHEN (high_amount_flag + night_flag + velocity_flag) >= 2 THEN 1 ELSE 0 END AS baseline_fraud_flag,
        (high_amount_flag + night_flag + velocity_flag + distance_flag) AS enhanced_risk_score,
        CASE WHEN (high_amount_flag + night_flag + velocity_flag + distance_flag) >= 2 THEN 1 ELSE 0 END AS enhanced_fraud_flag
    FROM scored_txns s
),
rule_unpivot AS (
    SELECT '1. High Amount (IQR)' AS rule_name, high_amount_flag AS pred, is_fraud FROM combined
    UNION ALL
    SELECT '2. Night Window (22-03)', night_flag, is_fraud FROM combined
    UNION ALL
    SELECT '3. Velocity (>=3 / 24h)', velocity_flag, is_fraud FROM combined
    UNION ALL
    SELECT '4. Geo Distance (>100 km)', distance_flag, is_fraud FROM combined
    UNION ALL
    SELECT '5. Baseline Combined (>=2 of 3)', baseline_fraud_flag, is_fraud FROM combined
    UNION ALL
    SELECT '6. Enhanced Combined (>=2 of 4)', enhanced_fraud_flag, is_fraud FROM combined
)
SELECT
    rule_name,
    SUM(pred) AS flagged_count,
    SUM(CASE WHEN pred = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) AS true_positives,
    SUM(CASE WHEN pred = 1 AND is_fraud = 0 THEN 1 ELSE 0 END) AS false_positives,
    SUM(CASE WHEN pred = 0 AND is_fraud = 1 THEN 1 ELSE 0 END) AS false_negatives,
    ROUND(
        SUM(CASE WHEN pred = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(pred), 0), 2
    ) AS precision_pct,
    ROUND(
        SUM(CASE WHEN pred = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_fraud), 0), 2
    ) AS recall_pct,
    ROUND(
        2.0 * SUM(CASE WHEN pred = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(pred) + SUM(is_fraud), 0), 2
    ) AS f1_score_pct
FROM rule_unpivot
GROUP BY rule_name
ORDER BY rule_name;
