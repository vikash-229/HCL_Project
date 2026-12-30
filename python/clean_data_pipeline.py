"""
Pandas Data Cleaning & Quality Audit Pipeline
Reads raw CSV files from data/raw/, applies explicit fixes without silently dropping rows,
writes cleaned & quarantined outputs to data/clean/, and saves data/clean/data_quality_log.csv.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"

CATEGORY_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("Groceries", ("INSTAMART", "DMART", "BIGBASKET", "ZEPTO", "RELIANCE SMART", "BLINKIT")),
    ("Rent & Utilities", ("HOSTEL", "RENT", "AIRTEL", "BESCOM", "ELECTRICITY", "WIFI", "FIBER")),
    ("Food & Dining", ("SWIGGY", "ZOMATO", "CANTEEN", "MESS", "CAFE", "FOOD COURT", "CHAI POINT", "DOMINOS")),
    ("Transport", ("METRO", "UBER", "RAPIDO", "OLA", "IRCTC")),
    ("Shopping & Personal", ("AMAZON", "MYNTRA", "ZARA", "DECATHLON", "FLIPKART", "NYKAA", "BOOKMYSHOW")),
    ("Subscriptions & Education", ("SPOTIFY", "COURSERA", "NOTION", "UDEMY", "YOUTUBE", "GOOGLE ONE", "ORACLE", "GITHUB")),
]

PAYMENT_MODE_MAP: Dict[str, str] = {
    "UPI": "UPI",
    "DEBIT CARD": "Debit Card",
    "DEBIT-CARD": "Debit Card",
    "DEBIT_CARD": "Debit Card",
    "CREDIT CARD": "Credit Card",
    "CREDIT-CARD": "Credit Card",
    "CREDIT_CARD": "Credit Card",
    "CASH": "Cash",
}

CANONICAL_CATEGORY_MAP: Dict[str, str] = {
    "RENT & UTILITIES": "Rent & Utilities",
    "FOOD & DINING": "Food & Dining",
    "GROCERIES": "Groceries",
    "TRANSPORT": "Transport",
    "SHOPPING & PERSONAL": "Shopping & Personal",
    "SUBSCRIPTIONS & EDUCATION": "Subscriptions & Education",
    "UNCATEGORISED": "Uncategorised",
}


def parse_mixed_date(val: object) -> pd.Timestamp:
    """Parse ISO and mixed date formats (DD/MM/YYYY, DD-Mon-YYYY, YYYY/MM/DD) safely."""
    if pd.isna(val):
        return pd.NaT
    text = str(val).strip()
    if not text:
        return pd.NaT
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y", "%Y/%m/%d"):
        try:
            return pd.Timestamp(pd.to_datetime(text, format=fmt, errors="raise"))
        except (ValueError, TypeError):
            continue
    return pd.NaT


def classify_merchant(merchant: str, raw_cat: object) -> str:
    """Resolve canonical category from raw_category or ordered keyword matching."""
    if pd.notna(raw_cat) and str(raw_cat).strip():
        key = str(raw_cat).strip().upper()
        if key in CANONICAL_CATEGORY_MAP:
            return CANONICAL_CATEGORY_MAP[key]
    upper_desc = merchant.upper()
    for category, keywords in CATEGORY_RULES:
        if any(kw in upper_desc for kw in keywords):
            return category
    return "Uncategorised"


def run_cleaning_pipeline() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    quality_log: List[Dict[str, object]] = []
    quarantine_frames: List[pd.DataFrame] = []

    def log_fix(issue: str, rule_applied: str, rows_affected: int) -> None:
        quality_log.append(
            {
                "issue": issue,
                "rule_applied": rule_applied,
                "rows_affected": int(rows_affected),
            }
        )

    # 1. Read raw tables as strings first to preserve every anomaly for auditing
    categories_df = pd.read_csv(RAW_DIR / "categories.csv", dtype=str, keep_default_na=False)
    budgets_df = pd.read_csv(RAW_DIR / "monthly_budgets.csv", dtype=str, keep_default_na=False)
    raw_df = pd.read_csv(RAW_DIR / "raw_expenses.csv", dtype=str, keep_default_na=False)

    initial_raw_count = len(raw_df)

    # Validate reference tables (categories & monthly_budgets)
    categories_df["category_name"] = categories_df["category_name"].str.strip()
    categories_df["is_essential"] = categories_df["is_essential"].str.strip().str.upper()

    budgets_df["budget_month"] = budgets_df["budget_month"].str.strip()
    budgets_df["category_name"] = budgets_df["category_name"].str.strip()
    for col in ("monthly_budget_inr", "warning_threshold_pct", "breach_threshold_pct"):
        budgets_df[col] = pd.to_numeric(budgets_df[col], errors="coerce")

    valid_cats = set(categories_df["category_name"])
    invalid_budget_cats = int((~budgets_df["category_name"].isin(valid_cats)).sum())
    log_fix(
        issue="Budget reference category check",
        rule_applied="Verified all monthly_budgets.category_name values exist in categories.csv.",
        rows_affected=invalid_budget_cats,
    )

    df = raw_df.copy()
    df["txn_id"] = df["txn_id"].str.strip()

    # 2. Quarantine exact duplicate txn_id rows (never silently drop)
    dup_mask = df.duplicated(subset=["txn_id"], keep="first")
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        dup_rows = df.loc[dup_mask].copy()
        dup_rows["quarantine_reason"] = "DUPLICATE_TXN_ID"
        quarantine_frames.append(dup_rows)
        df = df.loc[~dup_mask].copy()
    log_fix(
        issue="Duplicate txn_id rows",
        rule_applied="Detected repeated txn_id records via duplicated(keep='first') and moved duplicates to quarantined_expenses.csv.",
        rows_affected=dup_count,
    )

    # 3. Standardize inconsistent text casing and whitespace
    orig_merch = df["merchant_description"]
    clean_merch = orig_merch.str.replace(r"\s+", " ", regex=True).str.strip().str.upper()
    merch_fixed = int((orig_merch != clean_merch).sum())
    df["merchant_description"] = clean_merch

    orig_type = df["txn_type"]
    clean_type = orig_type.str.strip().str.upper()
    type_fixed = int((orig_type != clean_type).sum())
    df["txn_type"] = clean_type

    orig_cat = df["raw_category"]
    clean_cat = orig_cat.apply(
        lambda x: CANONICAL_CATEGORY_MAP.get(x.strip().upper(), x.strip()) if x.strip() else ""
    )
    cat_text_fixed = int((orig_cat != clean_cat).sum())
    df["raw_category"] = clean_cat

    orig_mode = df["payment_mode"]
    mapped_mode = orig_mode.apply(
        lambda x: PAYMENT_MODE_MAP.get(x.strip().upper(), x.strip()) if x.strip() else ""
    )
    mode_text_fixed = int(((orig_mode.str.strip() != "") & (orig_mode != mapped_mode)).sum())
    df["payment_mode"] = mapped_mode

    inconsistent_text_count = int(
        ((orig_merch != clean_merch) | (orig_type != clean_type) | (orig_cat != clean_cat) | ((orig_mode.str.strip() != "") & (orig_mode != mapped_mode))).sum()
    )
    log_fix(
        issue="Inconsistent text casing and spacing",
        rule_applied="Collapsed extra whitespace, uppercased merchant_description and txn_type, and mapped payment_mode/raw_category variants to canonical labels.",
        rows_affected=inconsistent_text_count,
    )

    # 4. Impute missing payment_mode (keep row in clean dataset with review flag)
    missing_mode_mask = df["payment_mode"].str.strip() == ""
    missing_mode_count = int(missing_mode_mask.sum())
    df["needs_review"] = missing_mode_mask
    df.loc[missing_mode_mask, "payment_mode"] = "Unknown"
    log_fix(
        issue="Missing payment_mode",
        rule_applied="Imputed blank payment_mode values with 'Unknown' and flagged needs_review=True without dropping rows.",
        rows_affected=missing_mode_count,
    )

    # 5. Parse mixed date formats and quarantine missing/invalid calendar dates
    raw_date_str = df["txn_date"].str.strip()
    non_iso_valid_mask = (raw_date_str != "") & (~raw_date_str.str.match(r"^\d{4}-\d{2}-\d{2}$"))
    parsed_dates = raw_date_str.apply(parse_mixed_date)

    mixed_date_fixed_count = int((non_iso_valid_mask & parsed_dates.notna()).sum())
    log_fix(
        issue="Non-ISO mixed date formats",
        rule_applied="Parsed DD/MM/YYYY, DD-Mon-YYYY, and YYYY/MM/DD date strings and standardized them to ISO YYYY-MM-DD.",
        rows_affected=mixed_date_fixed_count,
    )

    invalid_date_mask = parsed_dates.isna()
    invalid_date_count = int(invalid_date_mask.sum())
    if invalid_date_count > 0:
        bad_date_rows = df.loc[invalid_date_mask].copy()
        bad_date_rows["quarantine_reason"] = "INVALID_OR_MISSING_DATE"
        quarantine_frames.append(bad_date_rows)
        df = df.loc[~invalid_date_mask].copy()
        parsed_dates = parsed_dates.loc[~invalid_date_mask]
    log_fix(
        issue="Missing or invalid calendar dates",
        rule_applied="Moved records with blank or impossible dates (e.g., 2026-02-30) to quarantined_expenses.csv for manual review.",
        rows_affected=invalid_date_count,
    )

    df["txn_date"] = parsed_dates.dt.strftime("%Y-%m-%d")
    df["txn_month"] = parsed_dates.dt.strftime("%Y-%m")
    df["is_month_end_boundary"] = parsed_dates.dt.is_month_end

    # 6. Validate amount_inr and quarantine missing, non-numeric, or zero amounts
    numeric_amt = pd.to_numeric(df["amount_inr"], errors="coerce")
    bad_amt_mask = numeric_amt.isna() | (numeric_amt == 0)
    bad_amt_count = int(bad_amt_mask.sum())
    if bad_amt_count > 0:
        bad_amt_rows = df.loc[bad_amt_mask].copy()
        bad_amt_rows["quarantine_reason"] = "INVALID_MISSING_OR_ZERO_AMOUNT"
        quarantine_frames.append(bad_amt_rows)
        df = df.loc[~bad_amt_mask].copy()
        numeric_amt = numeric_amt.loc[~bad_amt_mask]
    log_fix(
        issue="Missing, non-numeric, or zero amount_inr",
        rule_applied="Coerced amount_inr to numeric and moved blank, 'N/A', or 0.00 rows to quarantined_expenses.csv.",
        rows_affected=bad_amt_count,
    )

    df["amount_inr"] = numeric_amt.astype(float)

    # 7. Fix sign errors on EXPENSE (< 0) and REFUND (> 0)
    wrong_exp_sign = (df["txn_type"] == "EXPENSE") & (df["amount_inr"] < 0)
    wrong_ref_sign = (df["txn_type"] == "REFUND") & (df["amount_inr"] > 0)
    sign_fix_count = int((wrong_exp_sign | wrong_ref_sign).sum())

    df.loc[wrong_exp_sign, "amount_inr"] = df.loc[wrong_exp_sign, "amount_inr"].abs()
    df.loc[wrong_ref_sign, "amount_inr"] = -df.loc[wrong_ref_sign, "amount_inr"].abs()
    log_fix(
        issue="Wrong sign on EXPENSE or REFUND amount",
        rule_applied="Enforced positive amount_inr for EXPENSE rows and negative amount_inr (-abs) for REFUND rows.",
        rows_affected=sign_fix_count,
    )

    # 8. Categorise blank raw_category rows and flag Uncategorised merchants
    blank_cat_mask = df["raw_category"].str.strip() == ""
    df["category_name"] = df.apply(
        lambda r: classify_merchant(r["merchant_description"], r["raw_category"]),
        axis=1,
    )
    df["is_uncategorised"] = df["category_name"] == "Uncategorised"

    auto_categorised_count = int((blank_cat_mask & (~df["is_uncategorised"])).sum())
    still_uncat_count = int(df["is_uncategorised"].sum())

    log_fix(
        issue="Blank raw_category mapped by keyword rules",
        rule_applied="Assigned standardized categories to blank raw_category rows using merchant keyword matching.",
        rows_affected=auto_categorised_count,
    )
    log_fix(
        issue="Unrecognized merchant descriptions",
        rule_applied="Tagged unmapped merchants as 'Uncategorised' with is_uncategorised=True so totals remain intact.",
        rows_affected=still_uncat_count,
    )

    # 9. Combine quarantined rows & verify 100% row conservation
    quarantined_df = (
        pd.concat(quarantine_frames, ignore_index=True)
        if quarantine_frames
        else pd.DataFrame(columns=list(raw_df.columns) + ["quarantine_reason"])
    )

    clean_cols = [
        "txn_id",
        "txn_date",
        "txn_month",
        "merchant_description",
        "payment_mode",
        "txn_type",
        "amount_inr",
        "category_name",
        "is_uncategorised",
        "is_month_end_boundary",
        "needs_review",
        "notes",
    ]
    clean_df = df[clean_cols].sort_values(["txn_date", "txn_id"]).reset_index(drop=True)

    assert len(clean_df) + len(quarantined_df) == initial_raw_count, (
        f"Row conservation failed: {len(clean_df)} + {len(quarantined_df)} != {initial_raw_count}"
    )

    # 10. Save cleaned datasets & data_quality_log.csv to data/clean/
    categories_df.to_csv(CLEAN_DIR / "categories.csv", index=False)
    budgets_df.to_csv(CLEAN_DIR / "monthly_budgets.csv", index=False)
    clean_df.to_csv(CLEAN_DIR / "clean_expenses.csv", index=False)
    quarantined_df.to_csv(CLEAN_DIR / "quarantined_expenses.csv", index=False)

    dq_log_df = pd.DataFrame(quality_log, columns=["issue", "rule_applied", "rows_affected"])
    dq_log_df.to_csv(CLEAN_DIR / "data_quality_log.csv", index=False)

    print(f"Cleaning complete -> {CLEAN_DIR}")
    print(f"  Raw rows        : {initial_raw_count}")
    print(f"  Clean rows      : {len(clean_df)}")
    print(f"  Quarantined rows: {len(quarantined_df)}")
    print(dq_log_df.to_string(index=False))


if __name__ == "__main__":
    run_cleaning_pipeline()
