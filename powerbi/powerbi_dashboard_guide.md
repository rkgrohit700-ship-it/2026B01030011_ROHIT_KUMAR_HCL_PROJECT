# Power BI Dashboard Build Guide (`.pbix`)

Because `.pbix` is a binary Power BI Desktop file, open **Power BI Desktop** (installed on your machine) and follow these steps to save `powerbi/Credit_Card_Fraud_Dashboard.pbix` in ~5 minutes.

---

## 1. Load Data
1. Open **Power BI Desktop** -> **Home > Get Data > Blank Query** -> **Advanced Editor**.
2. Paste the contents of [`power_query_load.m`](power_query_load.m) and click **Done**.
3. Rename the query to `fraud_detection_results` and click **Close & Apply**.
   *(Optional if connecting to live Oracle DB: use Get Data > Oracle Database and select the 4 views from `sql/04_powerbi_views.sql`.)*
4. Also load [`reports/rule_metrics_summary.csv`](../reports/rule_metrics_summary.csv) as `rule_metrics_summary` for the Rule Comparison chart.
5. Create a **Date / Category drill-down hierarchy**:
   - In the Fields pane, right-click `category` -> **Create hierarchy** (`Category_Merchant_Hierarchy`), then drag `merchant` under `category`.
   - Create a **Time hierarchy** (`Month_Day_Hour`): `month` -> `date` -> `hour`.

## 2. Add DAX Measures
Create a measures table (or add directly to `fraud_detection_results`) using the formulas in [`dax_measures.dax`](dax_measures.dax). Format rates (`Precision %`, `Recall %`, `F1 Score %`, `Labelled Fraud Rate %`) as **Percentage (2 decimals)** and `Fraud Dollar Exposure` as **Currency ($)**.

---

## 3. Recommended 3-Page Layout (Slicers + Drill-Down + Flagged View)

### Page 1: Executive Fraud Overview
- **Top Slicers (horizontal):** `month`, `category`, `state`, `risk_category`, `time_window` (`Night 22:00-03:59` vs `Day`)
- **KPI Cards (top row):**
  - `Total Transactions` (`100,000`)
  - `Labelled Fraud Count` (`1,237`) & `Labelled Fraud Rate %` (`1.24%`)
  - `Flagged Count (Baseline 3-Rule)` (`1,430`)
  - `Precision % (Baseline)` (`57.48%`)
  - `Recall % (Baseline)` (`66.45%`)
- **Visuals:**
  - **Line + Clustered Column Chart:** `hour` (0–23) on X-axis, `Total Transactions` on columns, `Labelled Fraud Rate %` on line -> clearly highlights the `00:00–03:59` spike (`12%–14.6%`) and `12:00 / 18:00` peaks.
  - **Clustered Bar Chart (Drill-down enabled):** Use `Category_Merchant_Hierarchy` (`category` -> `merchant`) with `Labelled Fraud Count` and `Flagged Count (Baseline 3-Rule)`. Turn on **Drill Down** so reviewers can click `misc_net` or `gas_transport` to inspect specific merchants.
  - **Donut Chart:** `risk_category` (`Low Risk`, `Medium Risk`, `High Risk`, `Very High Risk`).

### Page 2: Flagged Transactions Investigation View
- **Slicers:** `detection_outcome` (`True Positive`, `False Positive`, `False Negative`, `True Negative`), `risk_score` (0–3), `high_amount_flag`, `night_flag`, `velocity_flag`, `amt_band`
- **Confusion Matrix Table / Matrix Visual:**
  - Rows: `fraud_flag` (`0`, `1`) | Columns: `is_fraud` (`0`, `1`) | Values: `Total Transactions`
- **Detailed Flagged Transactions Table (Analyst Review Queue):**
  - Columns: `trans_num`, `trans_dt`, `cardholder_name`, `cc_num`, `category`, `merchant`, `amt`, `distance_km`, `velocity_24h`, `risk_score`, `fraud_flag`, `is_fraud`, `detection_outcome`
  - Add conditional formatting on `detection_outcome` (Green = `True Positive`, Amber = `False Positive`, Red = `False Negative`).

### Page 3: Rule Engine Comparison (3-Rule Baseline vs 4-Rule Distance)
- **Visual 1 (Clustered Column Chart from `rule_metrics_summary`):**
  - Axis: `Rule` | Values: `Precision_Pct`, `Recall_Pct`, `F1_Score_Pct`
- **Visual 2 (Scatter Plot):**
  - X-axis: `distance_km`, Y-axis: `amt`, Legend: `is_fraud` (shows the `> 100 km` separation that boosts recall from `66.45%` to `95.72%`).
- **Visual 3 (KPI Comparison Cards):**
  - Side-by-side `Baseline (57.48% P / 66.45% R)` vs `Enhanced 4-Rule (62.65% P / 95.72% R)` vs `Strict 4-Rule >= 3 (99.23% P / 62.41% R)`.

Save the file as `powerbi/Credit_Card_Fraud_Dashboard.pbix`.
