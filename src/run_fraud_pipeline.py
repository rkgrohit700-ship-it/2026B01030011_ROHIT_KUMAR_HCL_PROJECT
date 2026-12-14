"""
Credit Card Transaction Cleaning & Rule-Based Fraud Detection Pipeline.

Reproduces the cleaning steps from 2026B01030011_ROHIT_KUMAR_PROJECT.ipynb,
applies outlier and rule-based fraud flags, evaluates precision/recall against
labelled fraud (`is_fraud`), and exports Power BI-ready results.
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "credit_card_fraud.csv"
CLEAN_CSV = PROJECT_ROOT / "clean_transactions.csv"
RESULTS_CSV = PROJECT_ROOT / "fraud_detection_results.csv"
REPORTS_DIR = PROJECT_ROOT / "reports"


def haversine_km(lat1: pd.Series, lon1: pd.Series, lat2: pd.Series, lon2: pd.Series) -> pd.Series:
    """Compute great-circle distance in kilometers between cardholder and merchant."""
    lat1_r, lon1_r, lat2_r, lon2_r = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1_r) * np.cos(lat2_r) * np.sin(dlon / 2) ** 2
    return 6371.0 * 2.0 * np.arcsin(np.sqrt(a))


def compute_rolling_24h_velocity(df: pd.DataFrame) -> np.ndarray:
    """
    Count transactions per card (`cc_num`) in the trailing 24-hour window (inclusive).
    Expects `df` sorted by ['cc_num', 'trans_dt'].
    """
    ts = df["trans_dt"].to_numpy(dtype="datetime64[s]").astype(np.int64)
    cc = df["cc_num"].to_numpy()
    vel = np.zeros(len(df), dtype=np.int64)

    start = 0
    for i in range(len(df)):
        if i == 0 or cc[i] != cc[i - 1]:
            start = i
        while ts[i] - ts[start] > 86400:
            start += 1
        vel[i] = i - start + 1
    return vel


def audit_and_clean(raw_path: Path) -> tuple[pd.DataFrame, dict]:
    """Audit raw data defects and return the cleaned dataframe + audit report."""
    df = pd.read_csv(raw_path)

    t_raw = df["trans_date_trans_time"].astype(str)
    dt_iso = pd.to_datetime(t_raw, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    dt_dmy = pd.to_datetime(t_raw, format="%d/%m/%Y %H:%M", errors="coerce")

    audit = {
        "raw_rows": int(len(df)),
        "raw_columns": int(df.shape[1]),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "duplicate_trans_num": int(df["trans_num"].duplicated().sum()),
        "missing_counts_raw": {k: int(v) for k, v in df.isnull().sum().items() if v > 0},
        "negative_amt_rows_raw": int((df["amt"] < 0).sum()),
        "amt_over_10000_raw": int((df["amt"] > 10000).sum()),
        "date_format_iso_count": int(dt_iso.notna().sum()),
        "date_format_dmy_count": int(dt_dmy.notna().sum()),
        "raw_unique_categories": int(df["category"].nunique()),
        "raw_unique_states": sorted(df["state"].dropna().unique().tolist()),
        "raw_unique_genders": df["gender"].dropna().unique().tolist(),
        "unix_time_min": int(df["unix_time"].min()),
        "unix_time_max": int(df["unix_time"].max()),
    }

    # 1. Deduplicate exact rows
    df = df.drop_duplicates().reset_index(drop=True)

    # 2. Parse mixed date formats and dob
    t = df["trans_date_trans_time"].astype(str)
    d1 = pd.to_datetime(t, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    d2 = pd.to_datetime(t, format="%d/%m/%Y %H:%M", errors="coerce")
    df["trans_dt"] = d1.fillna(d2)
    df["dob"] = pd.to_datetime(df["dob"], errors="coerce")
    df = df.drop(columns=["trans_date_trans_time"])

    # 3. Standardize text and state codes
    df["category"] = df["category"].str.strip().str.lower().str.replace(" ", "_", regex=False)
    df["gender"] = df["gender"].str.strip().str.upper().str[0]
    df["merchant"] = df["merchant"].str.strip().str.replace("fraud_", "", regex=False)
    for col in ["city", "job", "first", "last", "street"]:
        df[col] = df[col].str.strip().str.title()

    df["state"] = df["state"].str.strip().str.upper()
    df.loc[~df["state"].str.fullmatch(r"[A-Z]{2}", na=False), "state"] = np.nan

    # 4. Fill missing customer fields from same cardholder (`cc_num`)
    for col in ["city", "job", "zip", "state"]:
        mode = df.groupby("cc_num")[col].transform(
            lambda s: s.mode().iloc[0] if s.notna().any() else np.nan
        )
        df[col] = df[col].fillna(mode)

    df["merch_lat"] = df["merch_lat"].fillna(df["lat"])

    # Track imputed/negative/extreme amounts
    df["amt_imputed"] = df["amt"].isnull().astype(int)
    df["amt"] = df["amt"].abs()
    df["amt"] = df["amt"].fillna(df.groupby("category")["amt"].transform("median"))

    df["amt_outlier"] = (df["amt"] > 10000).astype(int)
    df["amt"] = df["amt"].clip(upper=10000)

    # 5. Feature engineering
    df["hour"] = df["trans_dt"].dt.hour
    df["day_of_week"] = df["trans_dt"].dt.day_name()
    df["month"] = df["trans_dt"].dt.month
    df["date"] = df["trans_dt"].dt.date
    df["age"] = ((df["trans_dt"] - df["dob"]).dt.days / 365.25).astype(int)
    df["age_group"] = pd.cut(
        df["age"],
        [0, 25, 35, 45, 55, 65, 120],
        labels=["<25", "25-34", "35-44", "45-54", "55-64", "65+"],
    )
    df["amt_band"] = pd.cut(
        df["amt"],
        [0, 10, 50, 100, 500, 1000, 1e6],
        labels=["<10", "10-50", "50-100", "100-500", "500-1000", "1000+"],
    )
    df["distance_km"] = haversine_km(df["lat"], df["long"], df["merch_lat"], df["merch_long"]).round(2)
    df["is_night"] = df["hour"].isin([22, 23, 0, 1, 2, 3]).astype(int)

    assert df.duplicated().sum() == 0
    assert df.isnull().sum().sum() == 0
    assert (df["amt"] > 0).all()

    audit.update(
        {
            "clean_rows": int(len(df)),
            "clean_columns": int(df.shape[1]),
            "clean_unique_cards": int(df["cc_num"].nunique()),
            "clean_unique_merchants": int(df["merchant"].nunique()),
            "clean_unique_categories": int(df["category"].nunique()),
            "clean_unique_states": int(df["state"].nunique()),
            "amt_imputed_count": int(df["amt_imputed"].sum()),
            "amt_outlier_capped_count": int(df["amt_outlier"].sum()),
            "fraud_count": int(df["is_fraud"].sum()),
            "legit_count": int((df["is_fraud"] == 0).sum()),
            "fraud_rate_pct": round(float(df["is_fraud"].mean() * 100), 4),
            "midnight_hour0_count": int((df["hour"] == 0).sum()),
            "midnight_hour0_fraud_count": int(df.loc[df["hour"] == 0, "is_fraud"].sum()),
        }
    )

    return df, audit


def apply_fraud_rules(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Apply baseline 3 rules + distance rule and evaluate against `is_fraud`."""
    df = df.sort_values(["cc_num", "trans_dt"]).copy()

    # Rule 1: High amount via Tukey 3*IQR upper fence
    q1 = df["amt"].quantile(0.25)
    q3 = df["amt"].quantile(0.75)
    upper_limit = float(q3 + 3.0 * (q3 - q1))
    df["high_amount_flag"] = (df["amt"] > upper_limit).astype(int)

    # Rule 2: Late-night / midnight wrap-around hours (22:00 - 03:59)
    df["transaction_hour"] = df["trans_dt"].dt.hour
    df["night_flag"] = df["transaction_hour"].isin([22, 23, 0, 1, 2, 3]).astype(int)

    # Rule 3: Card velocity >= 3 transactions in rolling 24h
    df["velocity_24h"] = compute_rolling_24h_velocity(df)
    df["velocity_flag"] = (df["velocity_24h"] >= 3).astype(int)

    # Baseline 3-rule risk score (matches notebook)
    df["risk_score"] = df["high_amount_flag"] + df["night_flag"] + df["velocity_flag"]
    df["risk_category"] = np.select(
        [
            df["risk_score"] == 0,
            df["risk_score"] == 1,
            df["risk_score"] == 2,
            df["risk_score"] == 3,
        ],
        ["Low Risk", "Medium Risk", "High Risk", "Very High Risk"],
        default="Unknown",
    )
    df["fraud_flag"] = (df["risk_score"] >= 2).astype(int)

    # Rule 4: Merchant-to-cardholder distance > 100 km
    df["distance_flag"] = (df["distance_km"] > 100.0).astype(int)
    df["enhanced_risk_score"] = df["risk_score"] + df["distance_flag"]
    df["enhanced_fraud_flag"] = (df["enhanced_risk_score"] >= 2).astype(int)

    # Evaluate all rules
    y_true = df["is_fraud"]
    eval_specs = [
        ("Rule 1: High Amount (> $208.76)", df["high_amount_flag"]),
        ("Rule 2: Night Window (22:00-03:59)", df["night_flag"]),
        ("Rule 3: Velocity (>= 3 txns / 24h)", df["velocity_flag"]),
        ("Rule 4: Geo Distance (> 100 km)", df["distance_flag"]),
        ("Baseline Combined (3 Rules >= 2)", df["fraud_flag"]),
        ("Enhanced Combined (4 Rules >= 2)", df["enhanced_fraud_flag"]),
        ("Strict Combined (4 Rules >= 3)", (df["enhanced_risk_score"] >= 3).astype(int)),
    ]

    rows = []
    for name, pred in eval_specs:
        tn, fp, fn, tp = confusion_matrix(y_true, pred).ravel()
        rows.append(
            {
                "Rule": name,
                "Flagged": int(pred.sum()),
                "True_Positives": int(tp),
                "False_Positives": int(fp),
                "False_Negatives": int(fn),
                "True_Negatives": int(tn),
                "Precision_Pct": round(float(precision_score(y_true, pred, zero_division=0) * 100), 2),
                "Recall_Pct": round(float(recall_score(y_true, pred, zero_division=0) * 100), 2),
                "F1_Score_Pct": round(float(f1_score(y_true, pred, zero_division=0) * 100), 2),
            }
        )

    metrics_df = pd.DataFrame(rows)
    extra = {
        "iqr_q1": round(float(q1), 2),
        "iqr_q3": round(float(q3), 2),
        "iqr_upper_limit": round(upper_limit, 2),
    }
    return df, metrics_df, extra


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df_clean, audit = audit_and_clean(RAW_CSV)
    df_clean.to_csv(CLEAN_CSV, index=False)

    df_scored, metrics_df, extra = apply_fraud_rules(df_clean)
    audit.update(extra)

    df_scored.to_csv(RESULTS_CSV, index=False)
    metrics_df.to_csv(REPORTS_DIR / "rule_metrics_summary.csv", index=False)

    with open(REPORTS_DIR / "data_quality_audit.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    print("Pipeline finished successfully.")
    print(f"Raw rows: {audit['raw_rows']:,} -> Clean rows: {audit['clean_rows']:,}")
    print(f"IQR upper limit: ${audit['iqr_upper_limit']:.2f}")
    print("\nRule Comparison vs Labelled Fraud (is_fraud):")
    print(metrics_df.to_string(index=False))


if __name__ == "__main__":
    main()
