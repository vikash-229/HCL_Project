"""
Synthetic Dataset Generator for Personal Expense Tracker and Budget Dashboard
Domain: Banking and Finance (College Student / Young Professional in INR)

Generates deterministic CSV files into data/raw/ using a fixed random seed (42),
including intentional data-quality anomalies and rubric test cases:
  - Duplicates
  - Missing values
  - Invalid values
  - Inconsistent text (casing, whitespace, date formats)
  - Rubric test cases: uncategorised expenses, refund entries, month-end boundary dates
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List

SEED = 42
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"

CATEGORIES = [
    {"category_id": 1, "category_name": "Rent & Utilities", "is_essential": "Y"},
    {"category_id": 2, "category_name": "Food & Dining", "is_essential": "N"},
    {"category_id": 3, "category_name": "Groceries", "is_essential": "Y"},
    {"category_id": 4, "category_name": "Transport", "is_essential": "Y"},
    {"category_id": 5, "category_name": "Shopping & Personal", "is_essential": "N"},
    {"category_id": 6, "category_name": "Subscriptions & Education", "is_essential": "N"},
    {"category_id": 7, "category_name": "Uncategorised", "is_essential": "N"},
]

MONTHLY_BUDGET_CAPS: Dict[str, float] = {
    "Rent & Utilities": 8500.00,
    "Food & Dining": 4500.00,
    "Groceries": 3000.00,
    "Transport": 1800.00,
    "Shopping & Personal": 2500.00,
    "Subscriptions & Education": 1200.00,
}

MERCHANT_CATALOG: Dict[str, List[tuple]] = {
    "Rent & Utilities": [
        ("PG HOSTEL RENT", 7500, 7500, "UPI"),
        ("BESCOM ELECTRICITY BILL", 750, 1400, "UPI"),
        ("AIRTEL FIBER WIFI", 650, 999, "UPI"),
        ("AIRTEL PREPAID RECHARGE", 299, 799, "UPI"),
    ],
    "Food & Dining": [
        ("SWIGGY FOOD ORDER", 180, 680, "UPI"),
        ("ZOMATO DINING", 220, 890, "UPI"),
        ("CAMPUS CANTEEN", 60, 240, "Cash"),
        ("CHAI POINT CAFE", 90, 320, "UPI"),
        ("DOMINOS PIZZA", 350, 850, "Credit Card"),
    ],
    "Groceries": [
        ("DMART SUPERMARKET", 650, 1650, "Debit Card"),
        ("ZEPTO INSTANT GROCERY", 220, 780, "UPI"),
        ("BLINKIT DAILY NEEDS", 190, 720, "UPI"),
        ("BIGBASKET STAPLES", 550, 1350, "UPI"),
        ("SWIGGY INSTAMART FRESH", 240, 690, "UPI"),
    ],
    "Transport": [
        ("METRO CARD RECHARGE", 200, 650, "UPI"),
        ("UBER AUTO RIDE", 85, 340, "UPI"),
        ("RAPIDO BIKE TAXI", 45, 190, "UPI"),
        ("OLA CAB TRIP", 180, 560, "UPI"),
        ("IRCTC RAIL TICKET", 320, 1150, "Debit Card"),
    ],
    "Shopping & Personal": [
        ("AMAZON INDIA ORDER", 399, 1899, "Credit Card"),
        ("MYNTRA APPAREL", 599, 1799, "Credit Card"),
        ("FLIPKART ELECTRONICS", 499, 1999, "Credit Card"),
        ("NYKAA PERSONAL CARE", 280, 950, "UPI"),
        ("BOOKMYSHOW TICKETS", 320, 880, "UPI"),
    ],
    "Subscriptions & Education": [
        ("SPOTIFY STUDENT PLAN", 59, 59, "Debit Card"),
        ("YOUTUBE PREMIUM", 149, 189, "Debit Card"),
        ("COURSERA DATA COURSE", 499, 999, "Credit Card"),
        ("NOTION PLUS STUDENT", 250, 350, "Credit Card"),
        ("ORACLE STUDY GUIDE", 390, 890, "Debit Card"),
    ],
}

MONTH_BOUNDS = [
    ("2026-01", date(2026, 1, 1), date(2026, 1, 31)),
    ("2026-02", date(2026, 2, 1), date(2026, 2, 28)),
    ("2026-03", date(2026, 3, 1), date(2026, 3, 31)),
    ("2026-04", date(2026, 4, 1), date(2026, 4, 30)),
    ("2026-05", date(2026, 5, 1), date(2026, 5, 31)),
    ("2026-06", date(2026, 6, 1), date(2026, 6, 30)),
]


def write_categories(path: Path) -> int:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["category_id", "category_name", "is_essential"])
        writer.writeheader()
        writer.writerows(CATEGORIES)
    return len(CATEGORIES)


def write_monthly_budgets(path: Path) -> int:
    rows = []
    idx = 1
    for month_str, _, _ in MONTH_BOUNDS:
        for cat_name, cap in MONTHLY_BUDGET_CAPS.items():
            rows.append(
                {
                    "budget_id": f"BDG{idx:03d}",
                    "budget_month": month_str,
                    "category_name": cat_name,
                    "monthly_budget_inr": f"{cap:.2f}",
                    "warning_threshold_pct": "80.00",
                    "breach_threshold_pct": "100.00",
                }
            )
            idx += 1

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "budget_id",
                "budget_month",
                "category_name",
                "monthly_budget_inr",
                "warning_threshold_pct",
                "breach_threshold_pct",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def generate_raw_expenses(path: Path) -> Dict[str, int]:
    rng = random.Random(SEED)
    rows: List[Dict[str, str]] = []
    txn_counter = 1

    def next_id() -> str:
        nonlocal txn_counter
        val = f"TXN{txn_counter:04d}"
        txn_counter += 1
        return val

    # 1. Generate clean baseline transactions across 6 months (180 rows: 30/month)
    for month_str, start_d, end_d in MONTH_BOUNDS:
        days_in_month = (end_d - start_d).days + 1

        # Fixed monthly hostel rent on day 1-3
        rent_day = start_d + timedelta(days=rng.randint(0, 2))
        rows.append(
            {
                "txn_id": next_id(),
                "txn_date": rent_day.isoformat(),
                "merchant_description": f"PG HOSTEL RENT {month_str}",
                "payment_mode": "UPI",
                "txn_type": "EXPENSE",
                "amount_inr": "7500.00",
                "raw_category": rng.choice(["Rent & Utilities", ""]),
                "notes": "Monthly accommodation rent",
            }
        )

        # 27 regular variable transactions distributed across discretionary/essential categories
        non_rent_cats = [
            "Food & Dining",
            "Food & Dining",
            "Groceries",
            "Transport",
            "Shopping & Personal",
            "Subscriptions & Education",
            "Rent & Utilities",
        ]
        for _ in range(27):
            cat = rng.choice(non_rent_cats)
            if cat == "Rent & Utilities":
                merchant, low, high, mode = rng.choice(MERCHANT_CATALOG["Rent & Utilities"][1:])
            else:
                merchant, low, high, mode = rng.choice(MERCHANT_CATALOG[cat])

            d = start_d + timedelta(days=rng.randint(0, days_in_month - 2))
            amt = float(rng.randint(low, high))
            rows.append(
                {
                    "txn_id": next_id(),
                    "txn_date": d.isoformat(),
                    "merchant_description": f"{merchant} #{rng.randint(100, 999)}",
                    "payment_mode": mode,
                    "txn_type": "EXPENSE",
                    "amount_inr": f"{amt:.2f}",
                    "raw_category": cat if rng.random() < 0.35 else "",
                    "notes": "Regular expense",
                }
            )

        # 1 legitimate refund entry per month (6 total)
        refund_merchant, refund_amt, refund_mode, refund_cat = rng.choice(
            [
                ("AMAZON ORDER REFUND", -650.00, "Credit Card", "Shopping & Personal"),
                ("SWIGGY CANCELLED ORDER REFUND", -380.00, "UPI", "Food & Dining"),
                ("IRCTC TICKET REFUND", -350.00, "Debit Card", "Transport"),
                ("MYNTRA RETURN REFUND", -890.00, "Credit Card", "Shopping & Personal"),
            ]
        )
        ref_day = start_d + timedelta(days=rng.randint(10, days_in_month - 3))
        rows.append(
            {
                "txn_id": next_id(),
                "txn_date": ref_day.isoformat(),
                "merchant_description": refund_merchant,
                "payment_mode": refund_mode,
                "txn_type": "REFUND",
                "amount_inr": f"{refund_amt:.2f}",
                "raw_category": refund_cat,
                "notes": "Test case: refund entry",
            }
        )

        # 1 explicit month-end boundary transaction per month (6 total)
        rows.append(
            {
                "txn_id": next_id(),
                "txn_date": end_d.isoformat(),
                "merchant_description": rng.choice(["ZOMATO MONTH END TREAT", "OLA CAB MONTH END"]),
                "payment_mode": "UPI",
                "txn_type": "EXPENSE",
                "amount_inr": f"{rng.randint(420, 1150):.2f}",
                "raw_category": "",
                "notes": "Test case: month-end boundary date",
            }
        )

    # 2. Inject Uncategorised Merchant Test Cases (4 rows)
    uncat_samples = [
        ("2026-01-31", "LOCAL VENDOR QR 9821", "UPI", 380.00),
        ("2026-03-31", "POS TERMINAL 4410", "Debit Card", 540.00),
        ("2026-05-31", "UPI-UNKNOWN-7731", "UPI", 620.00),
        ("2026-06-19", "MISC CASH COUNTER 19", "Cash", 275.00),
    ]
    for d_str, merch, mode, amt in uncat_samples:
        rows.append(
            {
                "txn_id": next_id(),
                "txn_date": d_str,
                "merchant_description": merch,
                "payment_mode": mode,
                "txn_type": "EXPENSE",
                "amount_inr": f"{amt:.2f}",
                "raw_category": "",
                "notes": "Test case: uncategorised merchant",
            }
        )

    # 3. Inject Data-Quality Problems (20 dirty rows)
    # 3a. Exact Duplicates (5 rows)
    duplicate_indices = [4, 29, 64, 102, 145]
    for idx in duplicate_indices:
        dup = dict(rows[idx])
        dup["notes"] = "DQ issue: exact duplicate row"
        rows.append(dup)

    # 3b. Missing Values (5 rows: missing payment_mode, txn_date, or amount_inr)
    missing_rows = [
        {
            "txn_id": next_id(),
            "txn_date": "2026-02-14",
            "merchant_description": "ZOMATO VALENTINE DINNER",
            "payment_mode": "",
            "txn_type": "EXPENSE",
            "amount_inr": "950.00",
            "raw_category": "Food & Dining",
            "notes": "DQ issue: missing payment_mode",
        },
        {
            "txn_id": next_id(),
            "txn_date": "",
            "merchant_description": "DMART GROCERY BASKET",
            "payment_mode": "Debit Card",
            "txn_type": "EXPENSE",
            "amount_inr": "1120.00",
            "raw_category": "Groceries",
            "notes": "DQ issue: missing txn_date",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026-04-12",
            "merchant_description": "METRO SMART CARD",
            "payment_mode": "UPI",
            "txn_type": "EXPENSE",
            "amount_inr": "",
            "raw_category": "Transport",
            "notes": "DQ issue: missing amount_inr",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026-05-08",
            "merchant_description": "BLINKIT SNACKS",
            "payment_mode": "",
            "txn_type": "EXPENSE",
            "amount_inr": "340.00",
            "raw_category": "",
            "notes": "DQ issue: missing payment_mode",
        },
        {
            "txn_id": next_id(),
            "txn_date": "",
            "merchant_description": "UBER CAMPUS RIDE",
            "payment_mode": "UPI",
            "txn_type": "EXPENSE",
            "amount_inr": "210.00",
            "raw_category": "",
            "notes": "DQ issue: missing txn_date",
        },
    ]
    rows.extend(missing_rows)

    # 3c. Invalid Values (5 rows: negative EXPENSE, positive REFUND, impossible date, non-numeric amount, zero amount)
    invalid_rows = [
        {
            "txn_id": next_id(),
            "txn_date": "2026-02-30",
            "merchant_description": "SWIGGY INVALID DATE TEST",
            "payment_mode": "UPI",
            "txn_type": "EXPENSE",
            "amount_inr": "410.00",
            "raw_category": "Food & Dining",
            "notes": "DQ issue: invalid calendar date 2026-02-30",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026-03-18",
            "merchant_description": "AMAZON NEGATIVE EXPENSE TYPO",
            "payment_mode": "Credit Card",
            "txn_type": "EXPENSE",
            "amount_inr": "-250.00",
            "raw_category": "Shopping & Personal",
            "notes": "DQ issue: negative amount on EXPENSE",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026-04-22",
            "merchant_description": "FLIPKART POSITIVE REFUND",
            "payment_mode": "Credit Card",
            "txn_type": "REFUND",
            "amount_inr": "499.00",
            "raw_category": "Shopping & Personal",
            "notes": "DQ issue: positive sign on REFUND",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026-05-19",
            "merchant_description": "RAPIDO AMOUNT TEXT",
            "payment_mode": "UPI",
            "txn_type": "EXPENSE",
            "amount_inr": "N/A",
            "raw_category": "Transport",
            "notes": "DQ issue: non-numeric amount",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026-06-11",
            "merchant_description": "SPOTIFY ZERO CHARGE",
            "payment_mode": "Debit Card",
            "txn_type": "EXPENSE",
            "amount_inr": "0.00",
            "raw_category": "Subscriptions & Education",
            "notes": "DQ issue: zero amount transaction",
        },
    ]
    rows.extend(invalid_rows)

    # 3d. Inconsistent Text (5 rows: mixed date formats, messy casing, extra spaces, variant payment modes)
    inconsistent_rows = [
        {
            "txn_id": next_id(),
            "txn_date": "31/01/2026",
            "merchant_description": "  swiggy   late night cafe  ",
            "payment_mode": " upi ",
            "txn_type": "expense",
            "amount_inr": "460.00",
            "raw_category": "food & dining",
            "notes": "DQ issue: DD/MM/YYYY date and inconsistent casing/spaces",
        },
        {
            "txn_id": next_id(),
            "txn_date": "15-Mar-2026",
            "merchant_description": "dmart  monthly   mart",
            "payment_mode": "debit-card",
            "txn_type": "Expense",
            "amount_inr": "1280.00",
            "raw_category": "GROCERIES",
            "notes": "DQ issue: DD-Mon-YYYY date and variant payment_mode",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026/04/09",
            "merchant_description": "Amazon   Prime  Book",
            "payment_mode": "CREDIT_CARD",
            "txn_type": "EXPENSE",
            "amount_inr": "699.00",
            "raw_category": "shopping & personal",
            "notes": "DQ issue: slash date and underscore payment_mode",
        },
        {
            "txn_id": next_id(),
            "txn_date": "2026-05-24",
            "merchant_description": "  zomato  biryani  house ",
            "payment_mode": "Upi",
            "txn_type": "EXPENSE",
            "amount_inr": "530.00",
            "raw_category": "",
            "notes": "DQ issue: extra whitespace and mixed case",
        },
        {
            "txn_id": next_id(),
            "txn_date": "30/06/2026",
            "merchant_description": "  uber   airport   drop ",
            "payment_mode": "CASH ",
            "txn_type": "EXPENSE",
            "amount_inr": "740.00",
            "raw_category": "transport",
            "notes": "DQ issue: DD/MM/YYYY month-end date and trailing space",
        },
    ]
    rows.extend(inconsistent_rows)

    fieldnames = [
        "txn_id",
        "txn_date",
        "merchant_description",
        "payment_mode",
        "txn_type",
        "amount_inr",
        "raw_category",
        "notes",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return {
        "total_rows": len(rows),
        "clean_base_rows": 180,
        "uncategorised_test_rows": len(uncat_samples),
        "duplicates": len(duplicate_indices),
        "missing_values": len(missing_rows),
        "invalid_values": len(invalid_rows),
        "inconsistent_text": len(inconsistent_rows),
    }


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    cat_count = write_categories(RAW_DIR / "categories.csv")
    budget_count = write_monthly_budgets(RAW_DIR / "monthly_budgets.csv")
    exp_stats = generate_raw_expenses(RAW_DIR / "raw_expenses.csv")

    print(f"Generated synthetic dataset into {RAW_DIR} (seed={SEED}):")
    print(f"  categories.csv      : {cat_count} rows")
    print(f"  monthly_budgets.csv : {budget_count} rows")
    print(f"  raw_expenses.csv    : {exp_stats['total_rows']} rows")
    print("    - Clean base rows      :", exp_stats["clean_base_rows"])
    print("    - Uncategorised tests  :", exp_stats["uncategorised_test_rows"])
    print("    - Injected duplicates  :", exp_stats["duplicates"])
    print("    - Injected missing     :", exp_stats["missing_values"])
    print("    - Injected invalid     :", exp_stats["invalid_values"])
    print("    - Injected inconsistent:", exp_stats["inconsistent_text"])


if __name__ == "__main__":
    main()
