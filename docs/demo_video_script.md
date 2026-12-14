# Demo Video Walkthrough Script (2.5 – 3 Minutes)

Record your screen (using OBS Studio, Windows Clipchamp, or PowerPoint Screen Recording) while stepping through the notebook, Oracle SQL scripts, and Power BI dashboard.

---

### 0:00 – 0:25 | Intro & Problem Statement
- **Show:** `README.md` and `diagrams/star_schema.png`
- **Say:**  
  "Hi, I'm Rohit Kumar. This project is an end-to-end Credit Card Transaction and Fraud Pattern Analysis built with Python, Oracle SQL, and Power BI. The dataset has 101,500 raw transactions, and only 1.24% are labelled fraud—so accuracy alone is misleading, and we evaluate everything using Precision, Recall, and F1-Score."

### 0:25 – 1:05 | Data Cleaning & Edge Cases (Python)
- **Show:** `2026B01030011_ROHIT_KUMAR_PROJECT.ipynb` / `src/run_fraud_pipeline.py` and `docs/data_quality_report.md`
- **Say:**  
  "First, I audited and cleaned the raw file. I removed 1,500 duplicate transactions, parsed mixed ISO and DD/MM/YYYY timestamps, standardized 50 noisy category strings down to 14, fixed dirty state codes like `??` and `N.Y.`, and imputed missing customer fields using each cardholder's mode. Notice also that `unix_time` was truncated in the source data, so all time checks use the parsed `trans_dt` timestamp."

### 1:05 – 1:45 | Oracle Star Schema & Window Functions
- **Show:** `sql/01_ddl_star_schema.sql`, `sql/03_velocity_and_fraud_queries.sql`, `sql/04_powerbi_views.sql`
- **Say:**  
  "Next, I modeled the cleaned transactions into an Oracle Star Schema with `fact_transactions` and three dimensions: cardholder, merchant, and date. In `03_velocity_and_fraud_queries.sql`, I used Oracle window functions—specifically `COUNT(*) OVER (PARTITION BY cc_num ORDER BY trans_dt RANGE BETWEEN INTERVAL '24' HOUR PRECEDING AND CURRENT ROW)` and `LAG()`—to compute rolling 24-hour card velocity, and explicitly handled the midnight wrap-around window (`22, 23, 0, 1, 2, 3`) where fraud spikes to 12–14.6%."

### 1:45 – 2:35 | Power BI Dashboard Walkthrough
- **Show:** Power BI Desktop (`.pbix`) — click through Pages 1, 2, and 3
- **Say:**  
  "In Power BI, Page 1 shows overall KPIs—100k transactions, 1,237 frauds, and our baseline 3-rule engine achieving 57.48% precision and 66.45% recall. Filtering with the Category slicer shows all frauds sit in just 5 categories led by `misc_net` and `gas_transport`. On Page 2, I drill down from Category to Merchant and inspect the Flagged Transactions table comparing `fraud_flag` against `is_fraud` (TP, FP, FN). Finally, on Page 3, adding a 4th rule for distance over 100 km catches daytime noon and 6 PM frauds, pushing recall from 66.45% up to 95.72%."

### 2:35 – 2:55 | Wrap-Up
- **Show:** GitHub repo folder + `reports/figures/02_rule_precision_recall_comparison.png`
- **Say:**  
  "All code, Oracle SQL scripts, diagrams, and documentation are organized in the GitHub repository. Thanks for watching."
