-- ============================================================================
-- load_transactions.ctl
-- Oracle SQL*Loader control file for clean_transactions.csv
-- Run from project root:
--   sqlldr userid=scott/tiger@orclpdb control=sql/load_transactions.ctl log=sql/sqlldr_clean.log bad=sql/sqlldr_clean.bad
-- ============================================================================

OPTIONS (SKIP=1, DIRECT=TRUE, ERRORS=50)
LOAD DATA
INFILE 'clean_transactions.csv'
BADFILE 'sql/sqlldr_clean.bad'
DISCARDFILE 'sql/sqlldr_clean.dsc'
TRUNCATE
INTO TABLE stg_credit_card_txns
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    cc_num,
    merchant,
    category,
    amt,
    first_name,
    last_name,
    gender,
    street,
    city,
    state_code,
    zip_code,
    cust_lat,
    cust_long,
    city_pop,
    job_title,
    dob             DATE "YYYY-MM-DD",
    trans_num,
    unix_time_raw,
    merch_lat,
    merch_long,
    is_fraud,
    trans_dt        TIMESTAMP "YYYY-MM-DD HH24:MI:SS",
    amt_imputed,
    amt_outlier,
    trans_hour,
    day_of_week,
    trans_month,
    trans_date      DATE "YYYY-MM-DD",
    age,
    age_group,
    amt_band,
    distance_km,
    is_night
)
