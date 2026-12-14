"""
Generate the Star Schema diagram and analytical figures used in docs & README.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_CSV = PROJECT_ROOT / "fraud_detection_results.csv"
METRICS_CSV = PROJECT_ROOT / "reports" / "rule_metrics_summary.csv"
FIG_DIR = PROJECT_ROOT / "reports" / "figures"
DIAGRAM_PNG = PROJECT_ROOT / "diagrams" / "star_schema.png"


def draw_table_box(ax, x, y, w, title, cols, header_color="#1f4e78", bg_color="#f8fafc"):
    """Draw a clean ERD table card with header + PK/FK/UK badges."""
    row_h = 0.28
    header_h = 0.42
    total_h = header_h + len(cols) * row_h + 0.10

    # Card shadow
    shadow = patches.FancyBboxPatch(
        (x + 0.06, y - total_h - 0.06),
        w,
        total_h,
        boxstyle="round,pad=0.02,rounding_size=0.10",
        facecolor="#cbd5e1",
        edgecolor="none",
        zorder=1,
    )
    ax.add_patch(shadow)

    # Card body
    body = patches.FancyBboxPatch(
        (x, y - total_h),
        w,
        total_h,
        boxstyle="round,pad=0.02,rounding_size=0.10",
        facecolor=bg_color,
        edgecolor="#475569",
        linewidth=1.3,
        zorder=2,
    )
    ax.add_patch(body)

    # Header bar
    hdr = patches.FancyBboxPatch(
        (x, y - header_h),
        w,
        header_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=header_color,
        edgecolor="#334155",
        linewidth=1.1,
        zorder=3,
    )
    ax.add_patch(hdr)
    ax.text(
        x + w / 2,
        y - header_h / 2,
        title,
        ha="center",
        va="center",
        fontsize=10.5,
        fontweight="bold",
        color="white",
        zorder=4,
    )

    for idx, (col_name, col_type, key_tag) in enumerate(cols):
        cy = y - header_h - 0.16 - idx * row_h
        if key_tag:
            badge_color = "#b45309" if "PK" in key_tag else ("#0369a1" if "FK" in key_tag else "#4d7c0f")
            ax.text(
                x + 0.14,
                cy,
                key_tag,
                ha="left",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color=badge_color,
                zorder=4,
            )
        ax.text(
            x + 0.62,
            cy,
            col_name,
            ha="left",
            va="center",
            fontsize=8.2,
            fontweight="bold" if key_tag else "normal",
            color="#0f172a",
            zorder=4,
        )
        ax.text(
            x + w - 0.14,
            cy,
            col_type,
            ha="right",
            va="center",
            fontsize=7.5,
            color="#475569",
            zorder=4,
        )

    return total_h


def build_star_schema_diagram() -> None:
    DIAGRAM_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 9), dpi=180)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.5)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(
        7.0,
        9.15,
        "Oracle Star Schema — Credit Card Transaction & Fraud Analysis",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#0f172a",
    )
    ax.text(
        7.0,
        8.82,
        "100,000 deduplicated transactions | 1,500 cardholders | 15 merchants across 14 categories",
        ha="center",
        va="center",
        fontsize=9.5,
        color="#475569",
    )

    fact_cols = [
        ("trans_key", "NUMBER (IDENTITY)", "PK"),
        ("trans_num", "VARCHAR2(64)", "UK"),
        ("cardholder_key", "NUMBER", "FK"),
        ("merchant_key", "NUMBER", "FK"),
        ("date_key", "NUMBER(8)", "FK"),
        ("cc_num", "NUMBER(19)", ""),
        ("trans_dt", "TIMESTAMP(0)", ""),
        ("trans_hour", "NUMBER(2)", ""),
        ("amt", "NUMBER(12,2)", ""),
        ("amt_band", "VARCHAR2(20)", ""),
        ("age_at_txn", "NUMBER(3)", ""),
        ("age_group", "VARCHAR2(15)", ""),
        ("distance_km", "NUMBER(10,2)", ""),
        ("amt_imputed", "NUMBER(1)", ""),
        ("amt_outlier", "NUMBER(1)", ""),
        ("is_night", "NUMBER(1)", ""),
        ("is_fraud", "NUMBER(1)", ""),
    ]

    card_cols = [
        ("cardholder_key", "NUMBER (IDENTITY)", "PK"),
        ("cc_num", "NUMBER(19)", "UK"),
        ("first_name", "VARCHAR2(60)", ""),
        ("last_name", "VARCHAR2(60)", ""),
        ("gender", "CHAR(1)", ""),
        ("dob", "DATE", ""),
        ("job_title", "VARCHAR2(100)", ""),
        ("city", "VARCHAR2(80)", ""),
        ("state_code", "CHAR(2)", ""),
        ("zip_code", "NUMBER(10)", ""),
        ("home_lat / long", "NUMBER(9,6)", ""),
        ("city_pop", "NUMBER(12)", ""),
    ]

    merch_cols = [
        ("merchant_key", "NUMBER (IDENTITY)", "PK"),
        ("merchant_name", "VARCHAR2(120)", "UK"),
        ("category", "VARCHAR2(50)", "UK"),
    ]

    date_cols = [
        ("date_key", "NUMBER(8)", "PK"),
        ("full_date", "DATE", "UK"),
        ("year_num", "NUMBER(4)", ""),
        ("month_num", "NUMBER(2)", ""),
        ("month_name", "VARCHAR2(15)", ""),
        ("day_of_month", "NUMBER(2)", ""),
        ("day_of_week", "VARCHAR2(15)", ""),
        ("is_weekend", "NUMBER(1)", ""),
    ]

    draw_table_box(ax, 4.9, 8.2, 4.2, "FACT_TRANSACTIONS", fact_cols, header_color="#1e3a5f", bg_color="#f8fafc")
    draw_table_box(ax, 0.4, 8.0, 3.6, "DIM_CARDHOLDER", card_cols, header_color="#0f766e", bg_color="#f0fdfa")
    draw_table_box(ax, 10.0, 8.0, 3.6, "DIM_MERCHANT", merch_cols, header_color="#0f766e", bg_color="#f0fdfa")
    draw_table_box(ax, 10.0, 5.4, 3.6, "DIM_DATE", date_cols, header_color="#0f766e", bg_color="#f0fdfa")

    # Relationship connectors
    line_kw = dict(color="#334155", linewidth=1.6, zorder=1)
    # Cardholder -> Fact
    ax.plot([4.0, 4.9], [7.0, 7.0], **line_kw)
    ax.text(4.45, 7.18, "1 : N", ha="center", fontsize=8.5, fontweight="bold", color="#0f766e")
    # Merchant -> Fact
    ax.plot([9.1, 10.0], [6.75, 7.25], **line_kw)
    ax.text(9.55, 7.22, "1 : N", ha="center", fontsize=8.5, fontweight="bold", color="#0f766e")
    # Date -> Fact
    ax.plot([9.1, 10.0], [6.45, 4.7], **line_kw)
    ax.text(9.65, 5.75, "1 : N", ha="center", fontsize=8.5, fontweight="bold", color="#0f766e")

    # View callout
    note = patches.FancyBboxPatch(
        (0.4, 1.3),
        3.6,
        1.9,
        boxstyle="round,pad=0.05,rounding_size=0.12",
        facecolor="#fffbeb",
        edgecolor="#d97706",
        linewidth=1.2,
    )
    ax.add_patch(note)
    ax.text(2.2, 2.95, "Oracle Analytical Views", ha="center", fontsize=9.5, fontweight="bold", color="#92400e")
    ax.text(
        0.6,
        2.15,
        "• VW_FLAGGED_TRANSACTIONS\n  (IQR + Night + 24h Window Velocity + Dist)\n• VW_RULE_PERFORMANCE\n• VW_HOURLY_FRAUD_RISK\n• VW_MERCHANT_RISK_SUMMARY",
        ha="left",
        va="center",
        fontsize=8.0,
        color="#451a03",
    )

    plt.tight_layout()
    plt.savefig(DIAGRAM_PNG, dpi=180, bbox_inches="tight")
    plt.close(fig)


def build_analysis_charts() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(RESULTS_CSV)
    metrics = pd.read_csv(METRICS_CSV)

    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})

    # 1. Hourly fraud rate & midnight edge case
    hourly = df.groupby("hour").agg(total=("is_fraud", "count"), frauds=("is_fraud", "sum")).reset_index()
    hourly["fraud_rate_pct"] = hourly["frauds"] / hourly["total"] * 100

    fig, ax1 = plt.subplots(figsize=(11, 5), dpi=160)
    bar_colors = ["#dc2626" if h in [22, 23, 0, 1, 2, 3] else "#64748b" for h in hourly["hour"]]
    ax1.bar(hourly["hour"], hourly["fraud_rate_pct"], color=bar_colors, alpha=0.88, label="Fraud Rate (%)")
    ax1.set_xticks(range(24))
    ax1.set_xlabel("Transaction Hour (00 = Midnight)")
    ax1.set_ylabel("Fraud Rate (%)", color="#991b1b")
    ax1.set_title("Hourly Fraud Rate vs Transaction Volume (Midnight Wrap-Around Edge Case)")

    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.plot(hourly["hour"], hourly["total"], color="#1d4ed8", marker="o", linewidth=2, label="Total Transactions")
    ax2.set_ylabel("Total Transactions", color="#1e3a8a")

    ax1.annotate(
        "00:00–03:59 Spike\n(12.1% – 14.6% fraud)",
        xy=(1.5, 14.6),
        xytext=(4.5, 13.5),
        arrowprops=dict(arrowstyle="->", color="#991b1b"),
        fontsize=9,
        fontweight="bold",
        color="#991b1b",
    )
    ax1.annotate(
        "Daytime peaks:\n12:00 (3.06%) & 18:00 (2.80%)",
        xy=(12, 3.1),
        xytext=(13.2, 7.0),
        arrowprops=dict(arrowstyle="->", color="#334155"),
        fontsize=8.5,
        color="#1e293b",
    )
    plt.tight_layout()
    plt.savefig(FIG_DIR / "01_hourly_fraud_midnight_edge.png", dpi=160)
    plt.close(fig)

    # 2. Rule Precision / Recall / F1 Comparison
    short_labels = [
        "R1: High Amt\n(IQR)",
        "R2: Night\n(22-03h)",
        "R3: Velocity\n(>=3/24h)",
        "R4: Distance\n(>100 km)",
        "Baseline\n(3R >= 2)",
        "Enhanced\n(4R >= 2)",
        "Strict\n(4R >= 3)",
    ]
    x = np.arange(len(metrics))
    w = 0.25
    fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=160)
    b1 = ax.bar(x - w, metrics["Precision_Pct"], width=w, label="Precision (%)", color="#2563eb")
    b2 = ax.bar(x, metrics["Recall_Pct"], width=w, label="Recall (%)", color="#059669")
    b3 = ax.bar(x + w, metrics["F1_Score_Pct"], width=w, label="F1 Score (%)", color="#d97706")

    ax.set_xticks(x)
    ax.set_xticklabels(short_labels, fontsize=9)
    ax.set_ylabel("Score (%)")
    ax.set_ylim(0, 112)
    ax.set_title("Fraud Rule Evaluation vs Labelled Fraud (is_fraud)")
    ax.legend(frameon=False, loc="upper left", ncol=3)
    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.1f}", ha="center", va="bottom", fontsize=7.5)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "02_rule_precision_recall_comparison.png", dpi=160)
    plt.close(fig)

    # 3. Category fraud concentration
    cat = (
        df.groupby("category")
        .agg(total=("is_fraud", "count"), frauds=("is_fraud", "sum"), rate=("is_fraud", "mean"))
        .sort_values("rate", ascending=True)
        .reset_index()
    )
    cat["rate_pct"] = cat["rate"] * 100
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=160)
    colors = ["#dc2626" if f > 0 else "#cbd5e1" for f in cat["frauds"]]
    bars = ax.barh(cat["category"], cat["rate_pct"], color=colors)
    ax.set_xlabel("Fraud Rate (%)")
    ax.set_title("Fraud Rate by Merchant Category (All 1,237 Frauds Concentrated in 5 Categories)")
    for bar, (_, row) in zip(bars, cat.iterrows()):
        if row["frauds"] > 0:
            ax.text(
                bar.get_width() + 0.08,
                bar.get_y() + bar.get_height() / 2,
                f"{row['rate_pct']:.2f}% ({int(row['frauds'])} frauds)",
                va="center",
                fontsize=8.5,
                color="#7f1d1d",
                fontweight="bold",
            )
    ax.set_xlim(0, 5.6)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "03_category_fraud_concentration.png", dpi=160)
    plt.close(fig)

    # 4. Amount vs Distance scatter (sampled legit + all fraud)
    legit_sample = df[df["is_fraud"] == 0].sample(n=4000, random_state=42)
    fraud_rows = df[df["is_fraud"] == 1]

    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=160)
    ax.scatter(
        legit_sample["distance_km"],
        legit_sample["amt"],
        s=12,
        alpha=0.35,
        color="#64748b",
        label="Legitimate (4,000 sample)",
    )
    ax.scatter(
        fraud_rows["distance_km"],
        fraud_rows["amt"],
        s=18,
        alpha=0.65,
        color="#dc2626",
        label=f"Labelled Fraud (all {len(fraud_rows):,})",
    )
    ax.axvline(100, color="#0f766e", linestyle="--", linewidth=1.4, label="Rule 4 Threshold (100 km)")
    ax.axhline(208.76, color="#1d4ed8", linestyle="--", linewidth=1.4, label="Rule 1 Threshold ($208.76)")
    ax.set_ylim(0, 1800)
    ax.set_xlim(0, 1000)
    ax.set_xlabel("Cardholder-to-Merchant Distance (km)")
    ax.set_ylabel("Transaction Amount ($)")
    ax.set_title("Transaction Amount vs Geo Distance: Legitimate vs Fraudulent Clusters")
    ax.legend(frameon=False, loc="upper right")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "04_amount_vs_distance_fraud_scatter.png", dpi=160)
    plt.close(fig)


def main() -> None:
    build_star_schema_diagram()
    build_analysis_charts()
    print("Generated star_schema.png and 4 analysis charts in reports/figures/.")


if __name__ == "__main__":
    main()
