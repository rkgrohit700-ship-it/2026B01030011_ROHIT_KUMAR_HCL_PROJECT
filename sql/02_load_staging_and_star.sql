-- ============================================================================
-- 02_load_staging_and_star.sql
-- Populates star schema dimensions and fact table from stg_credit_card_txns.
-- Includes duplicate protection on trans_num before loading fact_transactions.
-- ============================================================================

-- 1. Load distinct cardholders (1,500 cards)
MERGE INTO dim_cardholder tgt
USING (
    SELECT
        cc_num,
        MAX(first_name) AS first_name,
        MAX(last_name)  AS last_name,
        MAX(gender)     AS gender,
        MAX(dob)        AS dob,
        MAX(job_title)  AS job_title,
        MAX(street)     AS street,
        MAX(city)       AS city,
        MAX(state_code) AS state_code,
        MAX(zip_code)   AS zip_code,
        MAX(cust_lat)   AS home_lat,
        MAX(cust_long)  AS home_long,
        MAX(city_pop)   AS city_pop
    FROM stg_credit_card_txns
    GROUP BY cc_num
) src
ON (tgt.cc_num = src.cc_num)
WHEN NOT MATCHED THEN
    INSERT (
        cc_num, first_name, last_name, gender, dob, job_title,
        street, city, state_code, zip_code, home_lat, home_long, city_pop
    )
    VALUES (
        src.cc_num, src.first_name, src.last_name, src.gender, src.dob, src.job_title,
        src.street, src.city, src.state_code, src.zip_code, src.home_lat, src.home_long, src.city_pop
    );

-- 2. Load distinct merchant + category combinations
MERGE INTO dim_merchant tgt
USING (
    SELECT DISTINCT merchant AS merchant_name, category
    FROM stg_credit_card_txns
) src
ON (tgt.merchant_name = src.merchant_name AND tgt.category = src.category)
WHEN NOT MATCHED THEN
    INSERT (merchant_name, category)
    VALUES (src.merchant_name, src.category);

-- 3. Load calendar dates present in transactions
MERGE INTO dim_date tgt
USING (
    SELECT DISTINCT
        TO_NUMBER(TO_CHAR(TRUNC(trans_dt), 'YYYYMMDD')) AS date_key,
        TRUNC(trans_dt)                                 AS full_date,
        EXTRACT(YEAR FROM trans_dt)                     AS year_num,
        EXTRACT(MONTH FROM trans_dt)                    AS month_num,
        TRIM(TO_CHAR(trans_dt, 'Month'))                AS month_name,
        EXTRACT(DAY FROM trans_dt)                      AS day_of_month,
        TRIM(TO_CHAR(trans_dt, 'Day'))                  AS day_of_week,
        CASE WHEN TO_CHAR(trans_dt, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('SAT', 'SUN')
             THEN 1 ELSE 0 END                          AS is_weekend
    FROM stg_credit_card_txns
) src
ON (tgt.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, full_date, year_num, month_num, month_name, day_of_month, day_of_week, is_weekend)
    VALUES (src.date_key, src.full_date, src.year_num, src.month_num, src.month_name, src.day_of_month, src.day_of_week, src.is_weekend);

-- 4. Load fact_transactions (deduplicated by trans_num using ROW_NUMBER)
INSERT INTO fact_transactions (
    trans_num, cardholder_key, merchant_key, date_key,
    cc_num, trans_dt, trans_hour, amt, amt_band,
    age_at_txn, age_group, merch_lat, merch_long, distance_km,
    amt_imputed, amt_outlier, is_night, is_fraud
)
SELECT
    s.trans_num,
    c.cardholder_key,
    m.merchant_key,
    TO_NUMBER(TO_CHAR(TRUNC(s.trans_dt), 'YYYYMMDD')) AS date_key,
    s.cc_num,
    s.trans_dt,
    EXTRACT(HOUR FROM s.trans_dt) AS trans_hour,
    s.amt,
    s.amt_band,
    s.age,
    s.age_group,
    s.merch_lat,
    s.merch_long,
    s.distance_km,
    s.amt_imputed,
    s.amt_outlier,
    -- Handle midnight wrap-around explicitly instead of BETWEEN 22 AND 3
    CASE WHEN EXTRACT(HOUR FROM s.trans_dt) IN (22, 23, 0, 1, 2, 3) THEN 1 ELSE 0 END AS is_night,
    s.is_fraud
FROM (
    SELECT stg.*,
           ROW_NUMBER() OVER (PARTITION BY stg.trans_num ORDER BY stg.trans_dt) AS rn
    FROM stg_credit_card_txns stg
) s
JOIN dim_cardholder c
  ON c.cc_num = s.cc_num
JOIN dim_merchant m
  ON m.merchant_name = s.merchant AND m.category = s.category
WHERE s.rn = 1
  AND NOT EXISTS (
      SELECT 1 FROM fact_transactions f WHERE f.trans_num = s.trans_num
  );

COMMIT;

-- Sanity check counts
SELECT 'dim_cardholder' AS table_name, COUNT(*) AS row_count FROM dim_cardholder
UNION ALL
SELECT 'dim_merchant', COUNT(*) FROM dim_merchant
UNION ALL
SELECT 'dim_date', COUNT(*) FROM dim_date
UNION ALL
SELECT 'fact_transactions', COUNT(*) FROM fact_transactions;
