-- ============================================================================
-- 03_queries_and_views.sql
-- Personal Expense Tracker and Budget Dashboard
-- Oracle SQL Reconciliation Queries & Power BI Reporting Views
-- ============================================================================

-- 1. View: Monthly Spend & Budget Variance (Power BI Primary Model)
CREATE OR REPLACE VIEW vw_monthly_category_spend AS
SELECT
    f.txn_month                                                AS budget_month,
    c.category_name,
    c.is_essential,
    SUM(CASE WHEN f.txn_type = 'EXPENSE' THEN f.amount_inr ELSE 0 END) AS gross_spend_inr,
    SUM(CASE WHEN f.txn_type = 'REFUND'  THEN f.amount_inr ELSE 0 END) AS total_refunds_inr,
    SUM(f.amount_inr)                                          AS net_spend_inr,
    NVL(b.monthly_budget_inr, 0)                               AS monthly_budget_inr,
    CASE
        WHEN NVL(b.monthly_budget_inr, 0) = 0 THEN 0
        ELSE ROUND((SUM(f.amount_inr) / b.monthly_budget_inr) * 100, 2)
    END                                                        AS utilization_pct,
    CASE
        WHEN NVL(b.monthly_budget_inr, 0) = 0 THEN 'UNBUDGETED'
        WHEN (SUM(f.amount_inr) / b.monthly_budget_inr) * 100 > b.breach_threshold_pct THEN 'BREACH'
        WHEN (SUM(f.amount_inr) / b.monthly_budget_inr) * 100 >= b.warning_threshold_pct THEN 'WARNING'
        ELSE 'SAFE'
    END                                                        AS budget_status
FROM fact_expenses f
JOIN dim_category c
  ON f.category_id = c.category_id
LEFT JOIN monthly_budgets b
  ON f.txn_month = b.budget_month
 AND f.category_id = b.category_id
GROUP BY
    f.txn_month,
    c.category_name,
    c.is_essential,
    b.monthly_budget_inr,
    b.warning_threshold_pct,
    b.breach_threshold_pct;

-- 2. View: Transaction-Level Fact View for Power BI Drill-Down & Slicers
CREATE OR REPLACE VIEW vw_powerbi_transactions AS
SELECT
    f.txn_id,
    f.txn_date,
    f.txn_month,
    TO_CHAR(f.txn_date, 'Mon YYYY') AS month_label,
    f.merchant_description,
    c.category_name,
    p.mode_name                     AS payment_mode,
    f.txn_type,
    f.amount_inr,
    f.is_uncategorised,
    f.is_month_end_boundary,
    f.notes
FROM fact_expenses f
JOIN dim_category c     ON f.category_id = c.category_id
JOIN dim_payment_mode p ON f.payment_mode_id = p.payment_mode_id;

-- 3. Reconciliation Query: Monthly Totals Check (Gross - Refunds = Net)
SELECT
    txn_month,
    COUNT(*)                                                           AS txn_count,
    SUM(CASE WHEN txn_type = 'EXPENSE' THEN amount_inr ELSE 0 END)     AS gross_outflow_inr,
    SUM(CASE WHEN txn_type = 'REFUND'  THEN ABS(amount_inr) ELSE 0 END) AS refunds_inr,
    SUM(amount_inr)                                                    AS net_spend_inr
FROM fact_expenses
GROUP BY txn_month
ORDER BY txn_month;

-- 4. Test Case Audit Queries
-- 4a. Flagged Uncategorised Expenses
SELECT txn_id, txn_date, merchant_description, amount_inr, payment_mode_id
FROM fact_expenses
WHERE is_uncategorised = 'Y'
ORDER BY txn_date;

-- 4b. Month-End Boundary Date Verification
SELECT txn_id, txn_date, txn_month, LAST_DAY(txn_date) AS expected_month_end, amount_inr
FROM fact_expenses
WHERE txn_date = LAST_DAY(txn_date)
ORDER BY txn_date;
