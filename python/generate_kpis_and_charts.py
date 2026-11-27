"""
KPI Computation & Visualization Script
Reads cleaned data from data/clean/, computes Banking & Finance KPIs,
saves reports/kpis.json, and generates 4 PNG charts in reports/charts/.

ASSUMPTIONS:
1. clean_expenses.csv has already been processed by clean_data_pipeline.py:
   - REFUND rows carry negative amount_inr values, while EXPENSE rows are positive.
   - Net Spend = SUM(amount_inr) = Gross Outflow - Total Refunds.
2. Uncategorised rows have no monthly cap in monthly_budgets.csv; they are
   included in total net spend and tracked via uncategorised_rate_pct.
3. Budget status thresholds follow Oracle PL/SQL rules per category per month:
   - SAFE: utilization < 80%
   - WARNING: 80% <= utilization <= 100%
   - BREACH: utilization > 100%
4. All monetary metrics are expressed in Indian Rupees (INR).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List
import matplotlib.pyplot as plt
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"


def classify_budget_status(utilization_pct: float, budget_cap: float) -> str:
    if budget_cap <= 0:
        return "UNBUDGETED"
    if utilization_pct > 100.0:
        return "BREACH"
    if utilization_pct >= 80.0:
        return "WARNING"
    return "SAFE"


def compute_kpis(expenses_df: pd.DataFrame, budgets_df: pd.DataFrame) -> Dict[str, Any]:
    total_txns = int(len(expenses_df))
    gross_outflow = float(expenses_df.loc[expenses_df["txn_type"] == "EXPENSE", "amount_inr"].sum())
    total_refunds = float(expenses_df.loc[expenses_df["txn_type"] == "REFUND", "amount_inr"].abs().sum())
    net_spend = float(expenses_df["amount_inr"].sum())

    active_months = sorted(expenses_df["txn_month"].unique().tolist())
    scoped_budgets = budgets_df[budgets_df["budget_month"].isin(active_months)].copy()
    total_budget_cap = float(scoped_budgets["monthly_budget_inr"].sum())

    overall_util_pct = round((net_spend / total_budget_cap) * 100.0, 2) if total_budget_cap > 0 else 0.0
    overall_variance = round(net_spend - total_budget_cap, 2)
    avg_monthly_spend = round(net_spend / len(active_months), 2) if active_months else 0.0

    # Uncategorised & month-end audit metrics
    uncat_mask = expenses_df["is_uncategorised"].astype(str).str.lower().isin(["true", "1", "y"])
    uncat_count = int(uncat_mask.sum())
    uncat_rate_pct = round((uncat_count / total_txns) * 100.0, 2) if total_txns > 0 else 0.0

    month_end_mask = expenses_df["is_month_end_boundary"].astype(str).str.lower().isin(["true", "1", "y"])
    month_end_count = int(month_end_mask.sum())
    month_end_spend = round(float(expenses_df.loc[month_end_mask, "amount_inr"].sum()), 2)

    # Monthly trend table
    monthly_budget_totals = (
        scoped_budgets.groupby("budget_month", as_index=False)["monthly_budget_inr"]
        .sum()
        .rename(columns={"budget_month": "txn_month", "monthly_budget_inr": "budget_cap_inr"})
    )
    monthly_agg = (
        expenses_df.groupby("txn_month", as_index=False)
        .agg(
            txn_count=("txn_id", "count"),
            gross_outflow_inr=("amount_inr", lambda s: float(s[s > 0].sum())),
            refunds_inr=("amount_inr", lambda s: float(s[s < 0].abs().sum())),
            net_spend_inr=("amount_inr", "sum"),
        )
        .merge(monthly_budget_totals, on="txn_month", how="left")
        .sort_values("txn_month")
    )

    # Category summary table
    cat_budget_totals = (
        scoped_budgets.groupby("category_name", as_index=False)["monthly_budget_inr"]
        .sum()
        .rename(columns={"monthly_budget_inr": "budget_cap_inr"})
    )
    cat_agg = (
        expenses_df.groupby("category_name", as_index=False)
        .agg(txn_count=("txn_id", "count"), net_spend_inr=("amount_inr", "sum"))
        .merge(cat_budget_totals, on="category_name", how="left")
        .fillna({"budget_cap_inr": 0.0})
        .sort_values("net_spend_inr", ascending=False)
    )
    cat_agg["share_pct"] = (cat_agg["net_spend_inr"] / net_spend * 100.0).round(2) if net_spend > 0 else 0.0
    cat_agg["utilization_pct"] = cat_agg.apply(
        lambda r: round((r["net_spend_inr"] / r["budget_cap_inr"]) * 100.0, 2) if r["budget_cap_inr"] > 0 else 0.0,
        axis=1,
    )

    # Monthly-category budget alert evaluation (Problem Area analysis)
    cat_month_spend = (
        expenses_df.groupby(["txn_month", "category_name"], as_index=False)["amount_inr"]
        .sum()
        .rename(columns={"txn_month": "budget_month", "amount_inr": "net_spend_inr"})
    )
    alert_df = scoped_budgets.merge(cat_month_spend, on=["budget_month", "category_name"], how="left").fillna(
        {"net_spend_inr": 0.0}
    )
    alert_df["utilization_pct"] = (alert_df["net_spend_inr"] / alert_df["monthly_budget_inr"] * 100.0).round(2)
    alert_df["variance_inr"] = (alert_df["net_spend_inr"] - alert_df["monthly_budget_inr"]).round(2)
    alert_df["status"] = alert_df.apply(
        lambda r: classify_budget_status(r["utilization_pct"], r["monthly_budget_inr"]), axis=1
    )

    warning_count = int((alert_df["status"] == "WARNING").sum())
    breach_count = int((alert_df["status"] == "BREACH").sum())

    problem_area_df = (
        alert_df[alert_df["status"].isin(["WARNING", "BREACH"])]
        .groupby("category_name", as_index=False)
        .agg(
            breach_months=("status", lambda s: int((s == "BREACH").sum())),
            warning_months=("status", lambda s: int((s == "WARNING").sum())),
            peak_utilization_pct=("utilization_pct", "max"),
            total_overspend_inr=("variance_inr", lambda s: round(float(s[s > 0].sum()), 2)),
        )
        .sort_values(["breach_months", "warning_months", "peak_utilization_pct"], ascending=False)
    )

    return {
        "summary_kpis": {
            "total_transactions": total_txns,
            "months_covered": active_months,
            "gross_outflow_inr": round(gross_outflow, 2),
            "total_refunds_inr": round(total_refunds, 2),
            "net_spend_inr": round(net_spend, 2),
            "total_budget_cap_inr": round(total_budget_cap, 2),
            "overall_budget_utilization_pct": overall_util_pct,
            "overall_budget_variance_inr": overall_variance,
            "avg_monthly_net_spend_inr": avg_monthly_spend,
            "uncategorised_txn_count": uncat_count,
            "uncategorised_rate_pct": uncat_rate_pct,
            "month_end_txn_count": month_end_count,
            "month_end_spend_inr": month_end_spend,
            "warning_event_count": warning_count,
            "breach_event_count": breach_count,
        },
        "monthly_trend": monthly_agg.round(2).to_dict(orient="records"),
        "by_category": cat_agg.round(2).to_dict(orient="records"),
        "problem_areas": problem_area_df.to_dict(orient="records"),
        "alert_details": alert_df[alert_df["status"].isin(["WARNING", "BREACH"])]
        .sort_values(["budget_month", "utilization_pct"], ascending=[True, False])
        .round(2)
        .to_dict(orient="records"),
    }


def save_charts(kpis: Dict[str, Any], expenses_df: pd.DataFrame, budgets_df: pd.DataFrame) -> List[Path]:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 140, "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})
    saved_paths: List[Path] = []

    # 1. Chart 1: Monthly Spend Trend vs Budget Cap
    m_df = pd.DataFrame(kpis["monthly_trend"])
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.plot(m_df["txn_month"], m_df["net_spend_inr"], marker="o", linewidth=2.4, color="#1D4ED8", label="Net Spend (INR)")
    ax.plot(
        m_df["txn_month"],
        m_df["budget_cap_inr"],
        linestyle="--",
        linewidth=1.8,
        color="#D97706",
        label="Monthly Budget Cap (INR)",
    )
    for _, row in m_df.iterrows():
        ax.annotate(f"₹{row['net_spend_inr']:,.0f}", (row["txn_month"], row["net_spend_inr"]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.5)
    ax.set_title("Monthly Net Spend Trend vs. Allocated Budget Cap (INR)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Month (YYYY-MM)", fontsize=10)
    ax.set_ylabel("Amount (INR)", fontsize=10)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(frameon=False)
    fig.tight_layout()
    p1 = CHARTS_DIR / "01_monthly_trend.png"
    fig.savefig(p1)
    plt.close(fig)
    saved_paths.append(p1)

    # 2. Chart 2: Spend by Category
    c_df = pd.DataFrame(kpis["by_category"]).sort_values("net_spend_inr", ascending=True)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    bars = ax.barh(c_df["category_name"], c_df["net_spend_inr"], color="#0F766E")
    for bar, share in zip(bars, c_df["share_pct"]):
        w = bar.get_width()
        ax.text(w + 400, bar.get_y() + bar.get_height() / 2, f"₹{w:,.0f} ({share:.1f}%)", va="center", fontsize=8.5)
    ax.set_title("Cumulative Net Expenditure by Category (INR & Share %)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Net Spend (INR)", fontsize=10)
    ax.set_ylabel("Expense Category", fontsize=10)
    ax.set_xlim(0, c_df["net_spend_inr"].max() * 1.24)
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    fig.tight_layout()
    p2 = CHARTS_DIR / "02_spend_by_category.png"
    fig.savefig(p2)
    plt.close(fig)
    saved_paths.append(p2)

    # 3. Chart 3: Budget Cap vs Actual Spend by Category
    b_df = pd.DataFrame(kpis["by_category"])
    b_df = b_df[b_df["budget_cap_inr"] > 0].sort_values("net_spend_inr", ascending=False)
    x = range(len(b_df))
    width = 0.36
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    ax.bar([i - width / 2 for i in x], b_df["budget_cap_inr"], width=width, color="#94A3B8", label="Allocated Budget Cap")
    ax.bar([i + width / 2 for i in x], b_df["net_spend_inr"], width=width, color="#1D4ED8", label="Actual Net Spend")
    ax.set_xticks(list(x))
    ax.set_xticklabels(b_df["category_name"], rotation=18, ha="right", fontsize=9)
    ax.set_title("Budget Cap vs. Actual Net Spend by Category (6-Month Total)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Expense Category", fontsize=10)
    ax.set_ylabel("Amount (INR)", fontsize=10)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(frameon=False)
    fig.tight_layout()
    p3 = CHARTS_DIR / "03_budget_vs_actual.png"
    fig.savefig(p3)
    plt.close(fig)
    saved_paths.append(p3)

    # 4. Chart 4: Problem Area (Categories Triggering 80% Warning & >100% Breach)
    prob_df = pd.DataFrame(kpis["problem_areas"])
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    if not prob_df.empty:
        prob_df = prob_df.sort_values("peak_utilization_pct", ascending=True)
        colors = ["#DC2626" if bm > 0 else "#D97706" for bm in prob_df["breach_months"]]
        bars = ax.barh(prob_df["category_name"], prob_df["peak_utilization_pct"], color=colors)
        ax.axvline(80, color="#D97706", linestyle="--", linewidth=1.4, label="80% Warning Threshold")
        ax.axvline(100, color="#DC2626", linestyle="--", linewidth=1.6, label="100% Breach Limit")
        for bar, bm, wm in zip(bars, prob_df["breach_months"], prob_df["warning_months"]):
            w = bar.get_width()
            ax.text(w + 1.5, bar.get_y() + bar.get_height() / 2, f"{w:.1f}% ({bm}B / {wm}W)", va="center", fontsize=8.5)
        ax.set_xlim(0, max(125, prob_df["peak_utilization_pct"].max() * 1.18))
        ax.legend(frameon=False, loc="lower right")
    ax.set_title("Problem Areas: Peak Monthly Utilization % & Breach/Warning Counts", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Peak Monthly Budget Utilization (%)", fontsize=10)
    ax.set_ylabel("Category", fontsize=10)
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    fig.tight_layout()
    p4 = CHARTS_DIR / "04_problem_area_alerts.png"
    fig.savefig(p4)
    plt.close(fig)
    saved_paths.append(p4)

    return saved_paths


def main() -> None:
    clean_exp_path = CLEAN_DIR / "clean_expenses.csv"
    clean_bdg_path = CLEAN_DIR / "monthly_budgets.csv"
    if not clean_exp_path.exists() or not clean_bdg_path.exists():
        raise FileNotFoundError("Cleaned CSVs missing in data/clean/. Run python/clean_data_pipeline.py first.")

    expenses_df = pd.read_csv(clean_exp_path)
    budgets_df = pd.read_csv(clean_bdg_path)

    kpis = compute_kpis(expenses_df, budgets_df)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    kpis_path = REPORTS_DIR / "kpis.json"
    with kpis_path.open("w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)

    chart_paths = save_charts(kpis, expenses_df, budgets_df)

    print(f"Saved KPI summary -> {kpis_path}")
    for cp in chart_paths:
        print(f"Saved chart       -> {cp}")


if __name__ == "__main__":
    main()
