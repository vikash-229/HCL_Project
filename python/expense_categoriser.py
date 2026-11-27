"""
Personal Expense Tracker and Budget Dashboard
Python Data Cleaning, Expense Categorisation & Monthly Reconciliation Script

Author: B.Tech 2nd-Year Data Analytics Student
Domain: Banking and Finance (INR)
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_EXPENSES_PATH = BASE_DIR / "data" / "raw_expenses.csv"
BUDGETS_PATH = BASE_DIR / "data" / "monthly_budgets.csv"
CLEANED_OUTPUT_PATH = BASE_DIR / "data" / "cleaned_expenses.csv"
QUALITY_REPORT_JSON = BASE_DIR / "data" / "data_quality_summary.json"

# Ordered keyword rules: specific grocery platforms precede delivery brand names
CATEGORY_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("Groceries", ("INSTAMART", "DMART", "BIGBASKET", "ZEPTO", "RELIANCE SMART", "BLINKIT")),
    ("Rent & Utilities", ("HOSTEL", "RENT", "AIRTEL", "BESCOM", "ELECTRICITY", "WIFI", "FIBER")),
    ("Food & Dining", ("SWIGGY", "ZOMATO", "CANTEEN", "MESS", "CAFE", "FOOD COURT")),
    ("Transport", ("METRO", "UBER", "RAPIDO", "OLA", "IRCTC")),
    ("Shopping & Personal", ("AMAZON", "MYNTRA", "ZARA", "DECATHLON", "FLIPKART", "NYKAA", "BOOKMYSHOW")),
    ("Subscriptions & Education", ("SPOTIFY", "COURSERA", "NOTION", "UDEMY", "YOUTUBE", "GOOGLE ONE", "ORACLE", "GITHUB", "BOOK PRINT")),
]


def categorise_merchant(description: str, existing_category: str = "") -> Tuple[str, bool]:
    """Assign a standardized category from merchant description."""
    if existing_category.strip():
        return existing_category.strip(), False

    upper_desc = description.upper()
    for category, keywords in CATEGORY_RULES:
        if any(keyword in upper_desc for keyword in keywords):
            return category, False

    return "Uncategorised", True


def is_month_end_boundary(txn_date: datetime) -> bool:
    """Return True if the transaction falls on the final calendar day of its month."""
    next_day = txn_date.replace(day=28)
    # Advance to next month safely
    if txn_date.month == 12:
        last_day = 31
    else:
        first_of_next = txn_date.replace(month=txn_date.month + 1, day=1)
        last_day = (first_of_next.toordinal() - txn_date.replace(day=1).toordinal())
    return txn_date.day == last_day


def evaluate_budget_status(net_spend: float, budget_cap: float, warn_pct: float = 80.0, breach_pct: float = 100.0) -> str:
    """Mirror the Oracle PL/SQL budget check logic."""
    if budget_cap <= 0:
        return "NO_BUDGET"
    utilization = (net_spend / budget_cap) * 100.0
    if utilization > breach_pct:
        return "BREACH"
    if utilization >= warn_pct:
        return "WARNING"
    return "SAFE"


def run_pipeline() -> None:
    if not RAW_EXPENSES_PATH.exists():
        raise FileNotFoundError(f"Missing input file: {RAW_EXPENSES_PATH}")

    # Load monthly budgets
    budgets: Dict[Tuple[str, str], Tuple[float, float, float]] = {}
    with BUDGETS_PATH.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["month"].strip(), row["category"].strip())
            budgets[key] = (
                float(row["monthly_budget_inr"]),
                float(row["warning_threshold_pct"]),
                float(row["breach_threshold_pct"]),
            )

    cleaned_rows: List[Dict[str, str]] = []
    source_monthly_net: Dict[str, float] = defaultdict(float)
    cleaned_monthly_net: Dict[str, float] = defaultdict(float)
    category_monthly_net: Dict[Tuple[str, str], float] = defaultdict(float)

    uncategorised_ids: List[str] = []
    refund_ids: List[str] = []
    month_end_ids: List[str] = []

    with RAW_EXPENSES_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            txn_id = row["txn_id"].strip()
            parsed_date = datetime.strptime(row["txn_date"].strip(), "%Y-%m-%d")
            txn_month = parsed_date.strftime("%Y-%m")
            amount_inr = float(row["amount_inr"])
            txn_type = row["txn_type"].strip().upper()

            # Normalize refund signs: refunds must always be negative net outflow
            if txn_type == "REFUND" and amount_inr > 0:
                amount_inr = -amount_inr

            category, is_uncat = categorise_merchant(row["merchant_description"], row.get("raw_category", ""))
            month_end_flag = is_month_end_boundary(parsed_date)

            if is_uncat:
                uncategorised_ids.append(txn_id)
            if txn_type == "REFUND":
                refund_ids.append(txn_id)
            if month_end_flag:
                month_end_ids.append(txn_id)

            source_monthly_net[txn_month] += float(row["amount_inr"])
            cleaned_monthly_net[txn_month] += amount_inr
            category_monthly_net[(txn_month, category)] += amount_inr

            cleaned_rows.append(
                {
                    "txn_id": txn_id,
                    "txn_date": parsed_date.strftime("%Y-%m-%d"),
                    "txn_month": txn_month,
                    "merchant_description": row["merchant_description"].strip(),
                    "payment_mode": row["payment_mode"].strip(),
                    "txn_type": txn_type,
                    "amount_inr": f"{amount_inr:.2f}",
                    "category": category,
                    "is_uncategorised": str(is_uncat).upper(),
                    "is_month_end_boundary": str(month_end_flag).upper(),
                    "notes": row.get("notes", "").strip(),
                }
            )

    # Write cleaned dataset
    fieldnames = list(cleaned_rows[0].keys())
    with CLEANED_OUTPUT_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    # Monthly reconciliation check
    reconciliation = []
    for month in sorted(source_monthly_net.keys()):
        src_total = round(source_monthly_net[month], 2)
        cln_total = round(cleaned_monthly_net[month], 2)
        variance = round(cln_total - src_total, 2)
        reconciliation.append(
            {
                "month": month,
                "source_net_inr": src_total,
                "cleaned_net_inr": cln_total,
                "variance_inr": variance,
                "status": "MATCHED" if variance == 0.0 else "MISMATCH",
            }
        )

    # Budget alert preview
    budget_alerts = []
    for (month, category), (cap, warn_pct, breach_pct) in sorted(budgets.items()):
        net_spend = round(category_monthly_net.get((month, category), 0.0), 2)
        utilization_pct = round((net_spend / cap) * 100.0, 2) if cap > 0 else 0.0
        status = evaluate_budget_status(net_spend, cap, warn_pct, breach_pct)
        if status in ("WARNING", "BREACH"):
            budget_alerts.append(
                {
                    "month": month,
                    "category": category,
                    "net_spend_inr": net_spend,
                    "budget_cap_inr": cap,
                    "utilization_pct": utilization_pct,
                    "status": status,
                }
            )

    summary = {
        "total_records_processed": len(cleaned_rows),
        "test_cases": {
            "uncategorised_expenses": uncategorised_ids,
            "refund_entries": refund_ids,
            "month_end_boundary_dates": month_end_ids,
        },
        "monthly_reconciliation": reconciliation,
        "budget_alerts_preview": budget_alerts,
    }

    with QUALITY_REPORT_JSON.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Python Expense Categorisation & Reconciliation Complete")
    print(f"Records Processed : {len(cleaned_rows)}")
    print(f"Uncategorised IDs : {', '.join(uncategorised_ids)}")
    print(f"Refund IDs        : {', '.join(refund_ids)}")
    print(f"Month-End IDs     : {', '.join(month_end_ids)}")
    for rec in reconciliation:
        print(f"  {rec['month']}: Source={rec['source_net_inr']:.2f} INR | Cleaned={rec['cleaned_net_inr']:.2f} INR | {rec['status']}")


if __name__ == "__main__":
    run_pipeline()
