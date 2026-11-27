"""
SQLite Load & Query Execution Pipeline
1. Creates data/expenses.db from sql/schema.sql
2. Loads cleaned CSVs from data/clean/ (categories.csv, monthly_budgets.csv, clean_expenses.csv)
3. Executes every named query in sql/queries.sql and writes each result to data/outputs/<query_name>.csv
"""

from __future__ import annotations

import csv
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"
QUERIES_PATH = BASE_DIR / "sql" / "queries.sql"
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "expenses.db"
OUTPUT_DIR = BASE_DIR / "data" / "outputs"


def parse_named_queries(sql_text: str) -> List[Tuple[str, str]]:
    """Split sql/queries.sql by '-- @name: <name>' markers into (name, sql) pairs."""
    pattern = re.compile(r"^--\s*@name:\s*(\S+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries: List[Tuple[str, str]] = []
    for idx, match in enumerate(matches):
        name = match.group(1)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        block = sql_text[start:end].strip()
        # Remove single-line comments and extract the SQL statement
        non_comment_lines = [line for line in block.splitlines() if not line.strip().startswith("--")]
        stmt = "\n".join(non_comment_lines).strip().rstrip(";")
        if stmt:
            queries.append((name, stmt))
    return queries


def to_bool_int(val: str) -> int:
    return 1 if str(val).strip().lower() in ("true", "1", "y", "yes") else 0


def load_cleaned_data(conn: sqlite3.Connection) -> None:
    categories_csv = CLEAN_DIR / "categories.csv"
    budgets_csv = CLEAN_DIR / "monthly_budgets.csv"
    expenses_csv = CLEAN_DIR / "clean_expenses.csv"

    for p in (categories_csv, budgets_csv, expenses_csv):
        if not p.exists():
            raise FileNotFoundError(
                f"Missing cleaned file {p}. Run python/clean_data_pipeline.py first."
            )

    # 1. Load dim_category
    category_id_map: Dict[str, int] = {}
    with categories_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            cat_id = int(row["category_id"])
            cat_name = row["category_name"].strip()
            conn.execute(
                "INSERT INTO dim_category (category_id, category_name, is_essential) VALUES (?, ?, ?)",
                (cat_id, cat_name, row["is_essential"].strip()),
            )
            category_id_map[cat_name] = cat_id

    # 2. Read clean_expenses.csv to build dim_date & dim_payment_mode cleanly
    with expenses_csv.open("r", encoding="utf-8", newline="") as f:
        expense_rows = list(csv.DictReader(f))

    seen_dates = {}
    payment_modes = set()
    for row in expense_rows:
        d_str = row["txn_date"].strip()
        if d_str not in seen_dates:
            dt = datetime.strptime(d_str, "%Y-%m-%d")
            seen_dates[d_str] = (
                d_str,
                dt.strftime("%Y-%m"),
                dt.year,
                dt.month,
                dt.day,
                dt.strftime("%b %Y"),
                to_bool_int(row["is_month_end_boundary"]),
            )
        payment_modes.add(row["payment_mode"].strip())

    # Insert dim_date
    conn.executemany(
        """
        INSERT INTO dim_date (
            date_key, txn_month, cal_year, cal_month, cal_day, month_label, is_month_end_boundary
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        sorted(seen_dates.values(), key=lambda x: x[0]),
    )

    # Insert dim_payment_mode
    mode_id_map: Dict[str, int] = {}
    for mode in sorted(payment_modes):
        cur = conn.execute("INSERT INTO dim_payment_mode (mode_name) VALUES (?)", (mode,))
        mode_id_map[mode] = int(cur.lastrowid)

    # 3. Load fact_monthly_budgets
    with budgets_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            cat_id = category_id_map[row["category_name"].strip()]
            conn.execute(
                """
                INSERT INTO fact_monthly_budgets (
                    budget_id, budget_month, category_id, monthly_budget_inr,
                    warning_threshold_pct, breach_threshold_pct
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    row["budget_id"].strip(),
                    row["budget_month"].strip(),
                    cat_id,
                    float(row["monthly_budget_inr"]),
                    float(row["warning_threshold_pct"]),
                    float(row["breach_threshold_pct"]),
                ),
            )

    # 4. Load fact_expenses
    fact_tuples = []
    for row in expense_rows:
        fact_tuples.append(
            (
                row["txn_id"].strip(),
                row["txn_date"].strip(),
                category_id_map[row["category_name"].strip()],
                mode_id_map[row["payment_mode"].strip()],
                row["merchant_description"].strip(),
                row["txn_type"].strip(),
                float(row["amount_inr"]),
                to_bool_int(row["is_uncategorised"]),
                to_bool_int(row["needs_review"]),
                row["notes"].strip(),
            )
        )

    conn.executemany(
        """
        INSERT INTO fact_expenses (
            txn_id, date_key, category_id, payment_mode_id, merchant_description,
            txn_type, amount_inr, is_uncategorised, needs_review, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        fact_tuples,
    )
    conn.commit()


def run_queries_and_export(conn: sqlite3.Connection) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    queries = parse_named_queries(QUERIES_PATH.read_text(encoding="utf-8"))

    for name, sql_stmt in queries:
        cur = conn.execute(sql_stmt)
        headers = [desc[0] for desc in cur.description]
        rows = cur.fetchall()
        out_path = OUTPUT_DIR / f"{name}.csv"
        with out_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)
        print(f"Exported {len(rows):>3} rows -> {out_path}")


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        load_cleaned_data(conn)
        run_queries_and_export(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
