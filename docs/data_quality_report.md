# Data Quality Report

**Source File:** `credit_card_fraud.csv` (101,500 rows, 22 columns)  
**Cleaned Output:** `clean_transactions.csv` (100,000 rows, 33 columns)  
**Audit Script:** `src/run_fraud_pipeline.py` (and `2026B01030011_ROHIT_KUMAR_PROJECT.ipynb`)

---

## 1. Summary of Defects Found & Fixes Applied

| Issue Category | Raw Observation | Action Taken | Impact / Post-Clean Status |
|---|---|---|---|
| **Duplicate Transactions** | `1,500` exact duplicate rows (`1,500` duplicate `trans_num` IDs) | Dropped exact duplicates with `drop_duplicates()` + `ROW_NUMBER()` guard in Oracle ETL | `101,500 -> 100,000` unique transactions (`0` duplicate IDs left) |
| **Mixed Date Formats** | `trans_date_trans_time` stored in two formats: `93,377` ISO (`%Y-%m-%d %H:%M:%S`) and `8,123` DMY (`%d/%m/%Y %H:%M`) | Two-pass `pd.to_datetime(..., errors='coerce')` with `fillna` | `0` unparsed timestamps (`2025-01-01 01:22:09` to `2025-12-31 23:44:29`) |
| **Truncated `unix_time`** | `unix_time` ranges `1,735,694` to `1,767,224` (7 digits instead of 10-digit epoch seconds) | Retained as `unix_time_raw` for traceability; all velocity windows use parsed `trans_dt` | Prevents broken 24h rolling window calculations |
| **Inconsistent Category Labels** | `50` distinct raw values (`SHOPPING_POS`, `gas transport`, `HOME`, etc.) | Trimmed whitespace, lowercased, replaced spaces with `_` | Standardized to **14** clean categories |
| **Dirty State Codes** | `19` raw values including `??`, `N.Y.`, `Texas`, `california` | Uppercased and validated against `[A-Z]{2}`; invalid strings nulled and filled from cardholder's other rows | Standardized to **15** valid US 2-letter state codes (`0` nulls) |
| **Inconsistent Gender Values** | `['M', 'F', 'Male', 'female']` | Stripped whitespace, uppercased first character | Standardized to `M` / `F` |
| **Merchant Prefix Noise** | Merchant names prefixed with `fraud_` (e.g. `fraud_Pagac-Wolf`) | Stripped `fraud_` prefix | Clean merchant names across **15** merchants |
| **Missing Values** | `amt` (3,057), `city` (2,025), `zip` (1,518), `job` (4,056), `merch_lat` (1,011) | `city/job/zip/state` imputed via cardholder (`cc_num`) mode; `merch_lat` filled from cardholder `lat`; `amt` filled via category median with `amt_imputed` flag | `0` remaining nulls (`3,000` rows flagged `amt_imputed = 1` after dedup) |
| **Negative & Extreme Amounts** | `58` negative amounts; `42` raw rows (`40` post-dedup) with `amt > $10,000` | Converted negative amounts via `.abs()`; flagged `amt_outlier = 1` for `amt > $10,000` and capped at `$10,000` | Clean positive amounts (`min = $0.48`, `median = $37.30`, `max = $10,000.00`) |

---

## 2. Three Specific Edge Cases Checked

### A. Class Imbalance (~80:1)
- Legitimate (`is_fraud = 0`): **98,763** rows (**98.763%**)
- Fraud (`is_fraud = 1`): **1,237** rows (**1.237%**)
- Because a naive "predict all 0" classifier already hits **98.76% accuracy**, accuracy is excluded as a primary KPI. All rules are judged on **Precision**, **Recall**, and **F1-Score**.

### B. Duplicate Transactions
- Raw file had `1,500` exact duplicate records inflating transaction counts and potentially triggering false velocity alerts (2+ identical swipes at the exact same timestamp).
- Deduplication in Python and `ROW_NUMBER() OVER (PARTITION BY trans_num)` in `sql/02_load_staging_and_star.sql` guarantees every transaction ID appears once.

### C. Midnight Time Wrap-Around Edge Case
- Fraud spikes sharply after midnight: **hour 0 (00:00–00:59)** has `1,139` transactions with `138` frauds (**12.12%** fraud rate), and hours `01`, `02`, `03` sit between **13.26% and 14.60%**.
- Because the late-night window runs **22:00 to 03:59**, a naive range check (`hour BETWEEN 22 AND 3`) fails in both SQL and Python (returns 0 rows). Both the Python code (`isin([22, 23, 0, 1, 2, 3])`) and Oracle SQL (`EXTRACT(HOUR FROM trans_dt) IN (22, 23, 0, 1, 2, 3)`) handle the midnight wrap-around explicitly.
- Note also that the `$10,000+` capped outliers (`amt_outlier = 1`, `40` rows) actually had **0% fraud (`0 / 40`)**—confirming they were synthetic/corrupted amounts rather than real fraud events, whereas genuine fraud sat mostly between `$200` and `$2,849`.
