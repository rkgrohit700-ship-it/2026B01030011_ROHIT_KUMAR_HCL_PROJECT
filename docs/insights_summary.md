# Insights Summary & Rule Evaluation

**Scope:** 100,000 cleaned transactions across 1,500 cards (`is_fraud = 1`: 1,237 transactions, 1.24% base rate).

---

## 1. Rule-by-Rule Performance vs Labelled Fraud

| Rule / Model | Flagged | True Positives | False Positives | False Negatives | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Rule 1: High Amount (`> $208.76`)** | 3,710 | 1,095 | 2,615 | 142 | 29.51% | 88.52% | 44.27% |
| **Rule 2: Night Window (`22:00–03:59`)** | 15,646 | 928 | 14,718 | 309 | 5.93% | 75.02% | 10.99% |
| **Rule 3: Velocity (`>= 3 txns / 24h`)** | 1,521 | 20 | 1,501 | 1,217 | 1.31% | 1.62% | 1.45% |
| **Rule 4: Geo Distance (`> 100 km`)** | 1,646 | 1,162 | 484 | 75 | 70.60% | 93.94% | 80.61% |
| **Baseline Combined (Rules 1–3 `>= 2`)** | 1,430 | 822 | 608 | 415 | **57.48%** | **66.45%** | **61.64%** |
| **Enhanced Combined (Rules 1–4 `>= 2`)** | 1,890 | 1,184 | 706 | 53 | **62.65%** | **95.72%** | **75.73%** |
| **Strict Combined (Rules 1–4 `>= 3`)** | 778 | 772 | 6 | 465 | **99.23%** | **62.41%** | **76.63%** |

![Rule Precision Recall Comparison](../reports/figures/02_rule_precision_recall_comparison.png)

---

## 2. Key Analytical Findings

1. **Combining weak single rules cuts false alerts dramatically (Notebook Baseline):**
   - Night Window alone flags `15,646` rows with only `5.93%` precision (too noisy for an analyst queue).
   - High Amount alone catches `88.52%` of fraud (`1,095 / 1,237`), but triggers `2,615` false positives.
   - Requiring **at least 2 of the 3 baseline rules (`risk_score >= 2`)** cuts the queue to `1,430` transactions and lifts precision to **57.48%** while keeping **66.45% recall** (`822` frauds caught).

2. **Why Velocity (`>= 3 txns / 24h`) underperformed on its own:**
   - Only `20` out of `1,521` velocity-flagged transactions were labelled fraud (**1.31% precision**, **1.62% recall**).
   - Across `100,000` annual transactions for `1,500` cards (~67 txns per card per year, or ~1 swipe every 5.5 days), burst swiping on the same card is uncommon in this dataset—most fraud happens as isolated high-value, distant swipes rather than rapid bursts. Velocity is still useful as a corroborating signal (all `16` transactions with `risk_score = 3` are high-priority), not as a standalone blocker.

3. **Extreme Fraud Concentration in Late-Night & Midnight Hours:**
   - Overall daytime (`04:00–21:59`) fraud rate is **0.37%**, compared to **5.93%** during `22:00–03:59` (~16x higher).
   - Specifically, **00:00–03:59** has fraud rates between **12.12% and 14.60%** every hour.
   - Outside night hours, **only two daytime hours show fraud**: **12:00 (`3.06%`, 156 frauds)** and **18:00 (`2.80%`, 153 frauds)**. Those `309` daytime frauds are the main reason the 3-rule baseline missed `415` frauds (because `night_flag = 0` at noon and 6 PM).

   ![Hourly Fraud and Midnight Edge Case](../reports/figures/01_hourly_fraud_midnight_edge.png)

4. **All 1,237 Frauds Come From 5 Merchant Categories:**
   - `misc_net`: **4.42%** (`258` frauds / `5,836` txns)
   - `gas_transport`: **2.88%** (`278` frauds / `9,669` txns)
   - `shopping_pos`: **2.73%** (`233` frauds / `8,544` txns)
   - `shopping_net`: **2.67%** (`234` frauds / `8,762` txns)
   - `grocery_pos`: **2.45%** (`234` frauds / `9,548` txns)
   - The remaining 9 categories (`food_dining`, `travel`, `home`, `entertainment`, `kids_pets`, `personal_care`, `health_fitness`, `misc_pos`, `grocery_net`) recorded **0 frauds**.

   ![Category Fraud Concentration](../reports/figures/03_category_fraud_concentration.png)

5. **Geo-Distance (`distance_km`) Is the Strongest Missed Signal:**
   - Legitimate transactions average **37.46 km** from the cardholder's home (median `34.92 km`, max `152.65 km`).
   - Fraudulent transactions average **370.54 km** (median `344.45 km`, max `1,432.19 km`).
   - Adding **Rule 4 (`distance_km > 100 km`)** solves the 12:00 and 18:00 false-negative blind spot: a `>= 2 of 4` threshold catches **95.72% of all fraud (`1,184 / 1,237`)** at **62.65% precision**, while a strict `>= 3 of 4` auto-block tier hits **99.23% precision** (`772` TP, only `6` false positives).

   ![Amount vs Distance Scatter](../reports/figures/04_amount_vs_distance_fraud_scatter.png)

---

## 3. Recommended Action Tiers for Operations

- **Tier 1 — Auto-Hold / Step-Up OTP (`4-Rule Score >= 3`):** `778` alerts, **99.23% precision** (virtually zero customer friction on valid swipes).
- **Tier 2 — Analyst Review Queue (`4-Rule Score = 2`):** `1,112` additional alerts, boosting total recall to **95.72%**.
- **Category & Time Prioritization:** Focus manual review on `misc_net`, `gas_transport`, `shopping_pos`, `shopping_net`, and `grocery_pos` during `00:00–03:59`, `12:00`, and `18:00`.
