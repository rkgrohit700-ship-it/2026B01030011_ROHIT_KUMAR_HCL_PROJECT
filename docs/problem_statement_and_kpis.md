# Problem Statement & KPI Definitions

**Project:** Credit Card Transaction and Fraud Pattern Analysis  
**Author:** Rohit Kumar (`2026B01030011`)  
**Dataset:** `credit_card_fraud.csv` (101,500 raw records -> 100,000 deduplicated transactions, Jan–Dec 2025)

---

## 1. Business Problem Statement

Card operations teams deal with a tough trade-off every day: fraud represents a tiny slice of total volume (only **1,237 out of 100,000** transactions here, or **1.24%**), yet flagging too aggressively blocks genuine customers and overwhelms analysts with false alerts.

In raw transaction feeds, analysts also cannot trust the data straight out of the box—mixed timestamp formats, duplicate swipes, missing customer demographics, negative/extreme amount glitches, and midnight boundary wrap-around bugs all distort simple threshold checks.

The objective of this project is to build an end-to-end fraud monitoring workflow using **Python**, **Oracle SQL**, and **Power BI** that:
1. Audits and cleans the raw transaction log (`101,500` -> `100,000` clean rows).
2. Implements rule-based anomaly flags (amount outliers, late-night/midnight window, rolling 24h card velocity via SQL window functions, and merchant-to-cardholder geo distance).
3. Evaluates flagged transactions directly against the ground-truth `is_fraud` label using **Precision**, **Recall**, and **F1-Score** instead of accuracy (which is misleading under ~80:1 class imbalance).
4. Surfaces flagged cases in an Oracle star schema and Power BI review dashboard with slicers and category-to-merchant drill-down.

---

## 2. Core Fraud Rules Implemented

| Rule ID | Rule Name | Logic / Threshold | Where Implemented |
|---|---|---|---|
| R1 | High Amount Outlier | `amt > Q3 + 3 * IQR` (`$208.76` on cleaned data) | Python & Oracle `PERCENTILE_CONT` |
| R2 | Night / Midnight Window | `hour IN (22, 23, 0, 1, 2, 3)` (handles midnight wrap-around) | Python & Oracle `EXTRACT(HOUR)` |
| R3 | Rolling 24h Velocity | `>= 3` transactions on same `cc_num` within trailing 24 hours | Python 2-pointer & Oracle `COUNT(*) OVER (... RANGE BETWEEN INTERVAL '24' HOUR PRECEDING AND CURRENT ROW)` |
| R4 | Geo-Distance Anomaly | `distance_km > 100 km` (Haversine distance from cardholder home) | Python & Oracle view |
| Baseline | 3-Rule Combined Flag | `high_amount_flag + night_flag + velocity_flag >= 2` | `fraud_flag` (Notebook baseline) |
| Enhanced | 4-Rule Combined Flag | `baseline_score + distance_flag >= 2` (or `>= 3` strict tier) | `enhanced_fraud_flag` |

---

## 3. KPI Definitions

| KPI | Formula / Definition | Purpose |
|---|---|---|
| **Total Transactions** | `COUNT(trans_num)` after deduplication (`100,000`) | Baseline transaction volume |
| **Labelled Fraud Count** | `SUM(is_fraud)` (`1,237`) | Ground-truth positive class |
| **Fraud Rate (%)** | `SUM(is_fraud) / COUNT(*) * 100` (`1.24%`) | Measures baseline class imbalance |
| **Flagged Transactions** | `SUM(fraud_flag)` (`1,430` baseline; `1,890` 4-rule) | Operational alert queue size |
| **True Positives (TP)** | `COUNT` where `flag = 1 AND is_fraud = 1` | Actual fraud caught by rules |
| **False Positives (FP)** | `COUNT` where `flag = 1 AND is_fraud = 0` | Legitimate transactions wrongly alerted |
| **False Negatives (FN)** | `COUNT` where `flag = 0 AND is_fraud = 1` | Missed fraud cases |
| **Precision (%)** | `TP / (TP + FP) * 100` | Alert quality — how many flagged alerts are real fraud |
| **Recall (%)** | `TP / (TP + FN) * 100` | Detection coverage — share of all fraud caught |
| **F1-Score (%)** | `2 * Precision * Recall / (Precision + Recall)` | Single balance metric for imbalanced data |
| **Fraud Exposure ($)** | `SUM(amt)` where `is_fraud = 1` (`$726,457.27`) | Total dollar value at risk from fraud |
| **Midnight Fraud Rate (%)** | `AVG(is_fraud)` for `hour = 0` (`12.12%`) | Tracks post-midnight risk concentration |
