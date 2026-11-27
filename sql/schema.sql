-- ============================================================================
-- sql/schema.sql
-- SQLite Star Schema for Personal Expense Tracker and Budget Dashboard
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_expenses;
DROP TABLE IF EXISTS fact_monthly_budgets;
DROP TABLE IF EXISTS dim_payment_mode;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS dim_date;

-- 1. Dimension: Date
CREATE TABLE dim_date (
    date_key                TEXT PRIMARY KEY,                  -- Format: YYYY-MM-DD
    txn_month               TEXT NOT NULL,                     -- Format: YYYY-MM
    cal_year                INTEGER NOT NULL CHECK (cal_year >= 2000),
    cal_month               INTEGER NOT NULL CHECK (cal_month BETWEEN 1 AND 12),
    cal_day                 INTEGER NOT NULL CHECK (cal_day BETWEEN 1 AND 31),
    month_label             TEXT NOT NULL,                     -- e.g., 'Jan 2026'
    is_month_end_boundary   INTEGER NOT NULL DEFAULT 0 CHECK (is_month_end_boundary IN (0, 1))
);

-- 2. Dimension: Category
CREATE TABLE dim_category (
    category_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name   TEXT NOT NULL UNIQUE,
    is_essential    TEXT NOT NULL DEFAULT 'N' CHECK (is_essential IN ('Y', 'N'))
);

-- 3. Dimension: Payment Mode
CREATE TABLE dim_payment_mode (
    payment_mode_id INTEGER PRIMARY KEY AUTOINCREMENT,
    mode_name       TEXT NOT NULL UNIQUE
);

-- 4. Fact: Monthly Category Budgets
CREATE TABLE fact_monthly_budgets (
    budget_id               TEXT PRIMARY KEY,
    budget_month            TEXT NOT NULL,
    category_id             INTEGER NOT NULL,
    monthly_budget_inr      REAL NOT NULL CHECK (monthly_budget_inr >= 0),
    warning_threshold_pct   REAL NOT NULL DEFAULT 80.0 CHECK (warning_threshold_pct > 0 AND warning_threshold_pct <= 100),
    breach_threshold_pct    REAL NOT NULL DEFAULT 100.0 CHECK (breach_threshold_pct >= warning_threshold_pct),
    UNIQUE (budget_month, category_id),
    FOREIGN KEY (category_id) REFERENCES dim_category(category_id)
);

-- 5. Fact: Personal Expense & Refund Transactions
CREATE TABLE fact_expenses (
    txn_id                  TEXT PRIMARY KEY,
    date_key                TEXT NOT NULL,
    category_id             INTEGER NOT NULL,
    payment_mode_id         INTEGER NOT NULL,
    merchant_description    TEXT NOT NULL,
    txn_type                TEXT NOT NULL CHECK (txn_type IN ('EXPENSE', 'REFUND')),
    amount_inr              REAL NOT NULL CHECK (amount_inr <> 0),
    is_uncategorised        INTEGER NOT NULL DEFAULT 0 CHECK (is_uncategorised IN (0, 1)),
    needs_review            INTEGER NOT NULL DEFAULT 0 CHECK (needs_review IN (0, 1)),
    notes                   TEXT,
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (category_id) REFERENCES dim_category(category_id),
    FOREIGN KEY (payment_mode_id) REFERENCES dim_payment_mode(payment_mode_id)
);

CREATE INDEX idx_fact_expenses_date ON fact_expenses (date_key);
CREATE INDEX idx_fact_expenses_cat ON fact_expenses (category_id);
