# Credit Card Transaction & Fraud Pattern Analysis

**Author:** Rohit Kumar (`2026B01030011`)  
**Stack:** Python (Pandas, NumPy, scikit-learn, Matplotlib) | Oracle SQL (Star Schema & Window Functions) | Power BI Desktop

This project analyzes 101,500 raw credit card transactions (`credit_card_fraud.csv`) to clean real-world data defects, detect suspicious spending patterns using rule-based flags and SQL window functions, and compare flagged alerts against ground-truth `is_fraud` labels under heavy class imbalance (1.24% fraud).

---

## Project Structure

```text
HCL_TECH_PROJECT/
├── 2026B01030011_ROHIT_KUMAR_PROJECT.ipynb   # Original exploratory & cleaning/rule notebook
├── src/
│   ├── run_fraud_pipeline.py                 # Reproducible Python cleaning, rules & evaluation script
│   └── generate_visuals.py                   # Generates star schema diagram and analysis charts
├── sql/
│   ├── 01_ddl_star_schema.sql                # Oracle DDL (staging, dimensions, fact, indexes)
│   ├── load_transactions.ctl                 # SQL*Loader control file for clean_transactions.csv
│   ├── 02_load_staging_and_star.sql          # MERGE/INSERT ETL with duplicate protection
│   ├── 03_velocity_and_fraud_queries.sql     # Rolling 24h velocity window functions & SQL precision/recall
│   └── 04_powerbi_views.sql                  # Analytical views for Power BI
├── diagrams/
│   ├── star_schema.mmd                       # Mermaid ERD source
│   └── star_schema.png                       # Star schema diagram
├── powerbi/
│   ├── power_query_load.m                    # Power Query M script
│   ├── dax_measures.dax                      # DAX KPI, precision, recall & confusion measures
│   └── powerbi_dashboard_guide.md            # 3-page dashboard build steps (slicers + drill-down)
├── docs/
│   ├── problem_statement_and_kpis.md         # Business problem, rules & KPI formulas
│   ├── data_quality_report.md                # Raw data audit, edge cases & cleaning summary
│   ├── insights_summary.md                   # Findings & operational recommendations
│   └── demo_video_script.md                  # 3-minute walkthrough recording script
├── reports/
│   ├── data_quality_audit.json
│   ├── rule_metrics_summary.csv
│   └── figures/                              # Analysis charts
├── requirements.txt
└── .gitignore
```

---

## Key Results at a Glance

- **Data Cleaning (`101,500 -> 100,000` rows):** Removed `1,500` exact duplicates, parsed mixed ISO (`93,377`) and `DD/MM/YYYY` (`8,123`) timestamps, standardized `50` category variants into `14` clean categories, fixed dirty state codes (`??`, `N.Y.`, `Texas`, `california` -> `15` valid codes), imputed missing cardholder attributes via `cc_num` mode, and capped `40` extreme amount glitches (`>$10,000`).
- **Class Imbalance & Edge Cases:** Only `1,237` transactions (`1.24%`) are fraudulent. Nighttime (`22:00–03:59`, wrapping across midnight) carries a **5.93%** fraud rate vs **0.37%** during daytime—with hours `00:00–03:59` peaking at **12.1%–14.6%**.

### Fraud Rule Comparison vs Labelled Fraud (`is_fraud`)

| Rule / Engine | Flagged | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rule 1: High Amount (`> $208.76` IQR fence) | 3,710 | 1,095 | 2,615 | 142 | 29.51% | 88.52% | 44.27% |
| Rule 2: Night Window (`22:00–03:59`) | 15,646 | 928 | 14,718 | 309 | 5.93% | 75.02% | 10.99% |
| Rule 3: Velocity (`>= 3 txns / 24h`) | 1,521 | 20 | 1,501 | 1,217 | 1.31% | 1.62% | 1.45% |
| Rule 4: Geo Distance (`> 100 km`) | 1,646 | 1,162 | 484 | 75 | 70.60% | 93.94% | 80.61% |
| **Baseline Combined (Rules 1–3 `>= 2`)** | **1,430** | **822** | **608** | **415** | **57.48%** | **66.45%** | **61.64%** |
| **Enhanced Combined (Rules 1–4 `>= 2`)** | **1,890** | **1,184** | **706** | **53** | **62.65%** | **95.72%** | **75.73%** |
| **Strict Combined (Rules 1–4 `>= 3`)** | **778** | **772** | **6** | **465** | **99.23%** | **62.41%** | **76.63%** |

---

## Star Schema

![Oracle Star Schema](diagrams/star_schema.png)

---

## How to Run Locally

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Run cleaning, fraud rules, and evaluation:**
   ```bash
   python src/run_fraud_pipeline.py
   python src/generate_visuals.py
   ```
   Outputs `clean_transactions.csv`, `fraud_detection_results.csv`, `reports/rule_metrics_summary.csv`, `reports/data_quality_audit.json`, and charts under `reports/figures/`.
3. **Run Oracle SQL scripts (in Oracle SQL*Plus / SQL Developer):**
   - Execute `sql/01_ddl_star_schema.sql`
   - Load `clean_transactions.csv` using `sql/load_transactions.ctl`
   - Run `sql/02_load_staging_and_star.sql`
   - Run `sql/03_velocity_and_fraud_queries.sql` and `sql/04_powerbi_views.sql`
4. **Build the Power BI Dashboard:**
   - Follow [`powerbi/powerbi_dashboard_guide.md`](powerbi/powerbi_dashboard_guide.md) using [`powerbi/power_query_load.m`](powerbi/power_query_load.m) and [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax).

---

## Further Reading

- [Problem Statement & KPI Definitions](docs/problem_statement_and_kpis.md)
- [Data Quality Report](docs/data_quality_report.md)
- [Insights Summary](docs/insights_summary.md)
- [Demo Video Script](docs/demo_video_script.md)
