"""
Automated Pipeline Verification Tests
Checks:
  1. No duplicate keys (clean_expenses, monthly_budgets, categories)
  2. No missing required fields
  3. Valid value ranges & sign rules (EXPENSE > 0, REFUND < 0, valid dates & thresholds)
  4. Python cleaned totals equal SQLite SQL totals (overall & monthly)
  5. Every fact row has a matching dimension row (referential integrity)
  6. Row conservation (clean + quarantined == raw; zero silent drops)

Prints PASS/FAIL per test case and saves reports/test_results.csv.
"""

from __future__ import annotations

import csv
import os
import sqlite3
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "expenses.db"
RESULTS_CSV = BASE_DIR / "reports" / "test_results.csv"


def load_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_no_duplicate_keys() -> Tuple[bool, str]:
    clean_exp = load_csv(CLEAN_DIR / "clean_expenses.csv")
    budgets = load_csv(CLEAN_DIR / "monthly_budgets.csv")
    categories = load_csv(CLEAN_DIR / "categories.csv")

    txn_ids = [r["txn_id"].strip() for r in clean_exp]
    dup_txns = len(txn_ids) - len(set(txn_ids))

    budget_keys = [(r["budget_month"].strip(), r["category_name"].strip()) for r in budgets]
    dup_budgets = len(budget_keys) - len(set(budget_keys))

    cat_ids = [r["category_id"].strip() for r in categories]
    dup_cats = len(cat_ids) - len(set(cat_ids))

    total_dups = dup_txns + dup_budgets + dup_cats
    passed = total_dups == 0
    detail = f"dup_txns={dup_txns}, dup_budgets={dup_budgets}, dup_categories={dup_cats}"
    return passed, detail


def test_no_missing_required_fields() -> Tuple[bool, str]:
    clean_exp = load_csv(CLEAN_DIR / "clean_expenses.csv")
    budgets = load_csv(CLEAN_DIR / "monthly_budgets.csv")
    categories = load_csv(CLEAN_DIR / "categories.csv")

    exp_required = (
        "txn_id",
        "txn_date",
        "txn_month",
        "merchant_description",
        "payment_mode",
        "txn_type",
        "amount_inr",
        "category_name",
    )
    missing_exp = 0
    for r in clean_exp:
        for col in exp_required:
            if not str(r.get(col, "")).strip():
                missing_exp += 1

    bdg_required = ("budget_id", "budget_month", "category_name", "monthly_budget_inr")
    missing_bdg = sum(
        1 for r in budgets for col in bdg_required if not str(r.get(col, "")).strip()
    )

    cat_required = ("category_id", "category_name", "is_essential")
    missing_cat = sum(
        1 for r in categories for col in cat_required if not str(r.get(col, "")).strip()
    )

    total_missing = missing_exp + missing_bdg + missing_cat
    passed = total_missing == 0
    detail = f"missing_exp={missing_exp}, missing_budgets={missing_bdg}, missing_cats={missing_cat}"
    return passed, detail


def test_valid_value_ranges() -> Tuple[bool, str]:
    clean_exp = load_csv(CLEAN_DIR / "clean_expenses.csv")
    budgets = load_csv(CLEAN_DIR / "monthly_budgets.csv")
    categories = load_csv(CLEAN_DIR / "categories.csv")

    errors: List[str] = []

    for r in clean_exp:
        tid = r["txn_id"]
        try:
            datetime.strptime(r["txn_date"].strip(), "%Y-%m-%d")
        except ValueError:
            errors.append(f"{tid}: invalid date {r['txn_date']}")

        ttype = r["txn_type"].strip()
        if ttype not in ("EXPENSE", "REFUND"):
            errors.append(f"{tid}: invalid txn_type {ttype}")

        try:
            amt = float(r["amount_inr"])
            if ttype == "EXPENSE" and amt <= 0:
                errors.append(f"{tid}: EXPENSE amount <= 0 ({amt})")
            if ttype == "REFUND" and amt >= 0:
                errors.append(f"{tid}: REFUND amount >= 0 ({amt})")
        except ValueError:
            errors.append(f"{tid}: non-numeric amount {r['amount_inr']}")

    for r in budgets:
        bid = r["budget_id"]
        cap = float(r["monthly_budget_inr"])
        warn = float(r["warning_threshold_pct"])
        breach = float(r["breach_threshold_pct"])
        if cap < 0 or not (0 < warn <= 100) or breach < warn:
            errors.append(f"{bid}: invalid budget thresholds")

    for r in categories:
        if r["is_essential"].strip() not in ("Y", "N"):
            errors.append(f"cat {r['category_id']}: invalid is_essential")

    passed = len(errors) == 0
    detail = "All value ranges valid" if passed else "; ".join(errors[:5])
    return passed, detail


def test_python_total_equals_sql_total() -> Tuple[bool, str]:
    if not DB_PATH.exists():
        return False, f"SQLite database missing: {DB_PATH}"

    clean_exp = load_csv(CLEAN_DIR / "clean_expenses.csv")
    py_total = round(sum(float(r["amount_inr"]) for r in clean_exp), 2)
    py_monthly: Dict[str, float] = defaultdict(float)
    for r in clean_exp:
        py_monthly[r["txn_month"].strip()] += float(r["amount_inr"])

    conn = sqlite3.connect(DB_PATH)
    try:
        sql_total_raw = conn.execute("SELECT COALESCE(SUM(amount_inr), 0) FROM fact_expenses").fetchone()[0]
        sql_total = round(float(sql_total_raw), 2)

        sql_monthly_rows = conn.execute(
            """
            SELECT d.txn_month, ROUND(SUM(f.amount_inr), 2)
            FROM fact_expenses f
            JOIN dim_date d ON f.date_key = d.date_key
            GROUP BY d.txn_month
            """
        ).fetchall()
    finally:
        conn.close()

    sql_monthly = {m: float(v) for m, v in sql_monthly_rows}
    month_mismatches = [
        m
        for m in set(py_monthly.keys()) | set(sql_monthly.keys())
        if round(py_monthly.get(m, 0.0) - sql_monthly.get(m, 0.0), 2) != 0.0
    ]

    passed = (round(py_total - sql_total, 2) == 0.0) and (len(month_mismatches) == 0)
    detail = f"python_net={py_total:.2f}, sql_net={sql_total:.2f}, month_mismatches={len(month_mismatches)}"
    return passed, detail


def test_fact_dimension_integrity() -> Tuple[bool, str]:
    if not DB_PATH.exists():
        return False, f"SQLite database missing: {DB_PATH}"

    conn = sqlite3.connect(DB_PATH)
    try:
        orphan_dates = conn.execute(
            "SELECT COUNT(*) FROM fact_expenses f LEFT JOIN dim_date d ON f.date_key = d.date_key WHERE d.date_key IS NULL"
        ).fetchone()[0]
        orphan_cats = conn.execute(
            "SELECT COUNT(*) FROM fact_expenses f LEFT JOIN dim_category c ON f.category_id = c.category_id WHERE c.category_id IS NULL"
        ).fetchone()[0]
        orphan_modes = conn.execute(
            "SELECT COUNT(*) FROM fact_expenses f LEFT JOIN dim_payment_mode p ON f.payment_mode_id = p.payment_mode_id WHERE p.payment_mode_id IS NULL"
        ).fetchone()[0]
        orphan_budget_cats = conn.execute(
            "SELECT COUNT(*) FROM fact_monthly_budgets b LEFT JOIN dim_category c ON b.category_id = c.category_id WHERE c.category_id IS NULL"
        ).fetchone()[0]
    finally:
        conn.close()

    total_orphans = orphan_dates + orphan_cats + orphan_modes + orphan_budget_cats
    passed = total_orphans == 0
    detail = (
        f"orphan_dates={orphan_dates}, orphan_cats={orphan_cats}, "
        f"orphan_modes={orphan_modes}, orphan_budget_cats={orphan_budget_cats}"
    )
    return passed, detail


def test_row_conservation() -> Tuple[bool, str]:
    raw_exp = load_csv(RAW_DIR / "raw_expenses.csv")
    clean_exp = load_csv(CLEAN_DIR / "clean_expenses.csv")
    quar_exp = load_csv(CLEAN_DIR / "quarantined_expenses.csv")

    raw_n, clean_n, quar_n = len(raw_exp), len(clean_exp), len(quar_exp)
    passed = (clean_n + quar_n) == raw_n and clean_n > 0
    detail = f"raw={raw_n}, clean={clean_n}, quarantined={quar_n}"
    return passed, detail


def test_dashboard_reloads_regenerated_csvs() -> Tuple[bool, str]:
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    from app.streamlit_app import load_cleaned_data

    with tempfile.TemporaryDirectory() as temp_dir:
        expenses_path = Path(temp_dir) / "expenses.csv"
        budgets_path = Path(temp_dir) / "budgets.csv"
        expenses_path.write_text("value\nbefore\n", encoding="utf-8")
        budgets_path.write_text("value\nbudget\n", encoding="utf-8")

        expenses_mtime_ns = expenses_path.stat().st_mtime_ns
        budgets_mtime_ns = budgets_path.stat().st_mtime_ns
        first_expenses, _ = load_cleaned_data(
            str(expenses_path), str(budgets_path), expenses_mtime_ns, budgets_mtime_ns
        )

        updated_mtime_ns = expenses_mtime_ns + 1_000_000_000
        expenses_path.write_text("value\nafter\n", encoding="utf-8")
        os.utime(expenses_path, ns=(updated_mtime_ns, updated_mtime_ns))
        second_expenses, _ = load_cleaned_data(
            str(expenses_path),
            str(budgets_path),
            expenses_path.stat().st_mtime_ns,
            budgets_mtime_ns,
        )

    passed = (
        first_expenses.loc[0, "value"] == "before"
        and second_expenses.loc[0, "value"] == "after"
    )
    detail = (
        "Dashboard cache reflects regenerated CSV contents"
        if passed
        else "Dashboard returned stale CSV contents"
    )
    return passed, detail


def main() -> int:
    required_paths = [
        RAW_DIR / "raw_expenses.csv",
        CLEAN_DIR / "clean_expenses.csv",
        CLEAN_DIR / "quarantined_expenses.csv",
        CLEAN_DIR / "monthly_budgets.csv",
        CLEAN_DIR / "categories.csv",
    ]
    missing_files = [str(p) for p in required_paths if not p.exists()]
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    results: List[Dict[str, str]] = []

    if missing_files:
        msg = f"Missing required input files: {', '.join(missing_files)}"
        print(f"FAIL | prerequisite_files | {msg}")
        results.append(
            {"test_name": "prerequisite_files", "status": "FAIL", "details": msg, "checked_at": timestamp}
        )
    else:
        checks = [
            ("no_duplicate_keys", test_no_duplicate_keys),
            ("no_missing_required_fields", test_no_missing_required_fields),
            ("valid_value_ranges", test_valid_value_ranges),
            ("python_total_equals_sql_total", test_python_total_equals_sql_total),
            ("fact_dimension_referential_integrity", test_fact_dimension_integrity),
            ("row_conservation_no_silent_drops", test_row_conservation),
            ("dashboard_reloads_regenerated_csvs", test_dashboard_reloads_regenerated_csvs),
        ]
        for name, fn in checks:
            try:
                passed, details = fn()
            except Exception as exc:
                passed, details = False, f"Exception: {exc}"
            status = "PASS" if passed else "FAIL"
            print(f"{status} | {name} | {details}")
            results.append(
                {"test_name": name, "status": status, "details": details, "checked_at": timestamp}
            )

    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["test_name", "status", "details", "checked_at"])
        writer.writeheader()
        writer.writerows(results)

    print(f"Saved test results -> {RESULTS_CSV}")
    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
