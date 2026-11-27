-- ============================================================================
-- sql/queries.sql
-- 7 Analytical SQL Queries Answering Core Business Questions
-- Target Engine: SQLite 3.x (with Oracle SQL differences marked inline)
-- ============================================================================

-- @name: q1_category_share
-- Business Question 1: Which expense categories account for the largest share of net INR spend?
SELECT
    c.category_name,
    c.is_essential,
    COUNT(f.txn_id) AS txn_count,
    ROUND(SUM(f.amount_inr), 2) AS net_spend_inr,
    ROUND(
        100.0 * SUM(f.amount_inr) / NULLIF((SELECT SUM(amount_inr) FROM fact_expenses), 0),
        2
    ) AS share_of_total_pct
FROM fact_expenses f
JOIN dim_category c ON f.category_id = c.category_id
GROUP BY c.category_name, c.is_essential
ORDER BY net_spend_inr DESC;
-- ORACLE DIFFERENCE: In Oracle, you can use RATIO_TO_REPORT(SUM(f.amount_inr)) OVER () * 100 instead of the scalar subquery.

-- @name: q2_budget_alerts_case
-- Business Question 2: Which categories triggered the 80% WARNING or >100% BREACH threshold each month?
SELECT
    d.txn_month AS budget_month,
    c.category_name,
    ROUND(COALESCE(SUM(f.amount_inr), 0), 2) AS net_spend_inr,
    ROUND(b.monthly_budget_inr, 2) AS monthly_budget_inr,
    ROUND(COALESCE(SUM(f.amount_inr), 0) - b.monthly_budget_inr, 2) AS variance_inr,
    ROUND(COALESCE(SUM(f.amount_inr), 0) * 100.0 / NULLIF(b.monthly_budget_inr, 0), 2) AS utilization_pct,
    CASE
        WHEN COALESCE(SUM(f.amount_inr), 0) * 100.0 / NULLIF(b.monthly_budget_inr, 0) > b.breach_threshold_pct THEN 'BREACH'
        WHEN COALESCE(SUM(f.amount_inr), 0) * 100.0 / NULLIF(b.monthly_budget_inr, 0) >= b.warning_threshold_pct THEN 'WARNING'
        ELSE 'SAFE'
    END AS budget_status
FROM fact_monthly_budgets b
JOIN dim_category c ON b.category_id = c.category_id
LEFT JOIN dim_date d ON d.txn_month = b.budget_month
LEFT JOIN fact_expenses f ON f.date_key = d.date_key AND f.category_id = b.category_id
GROUP BY b.budget_month, d.txn_month, c.category_name, b.monthly_budget_inr, b.warning_threshold_pct, b.breach_threshold_pct
ORDER BY b.budget_month, utilization_pct DESC;
-- ORACLE DIFFERENCE: Replace COALESCE with NVL if preferred, and derive txn_month via TO_CHAR(txn_date, 'YYYY-MM').

-- @name: q3_monthly_spend_mom_lag
-- Business Question 3: How does net monthly spend evolve over time, and what is the MoM change?
WITH monthly_totals AS (
    SELECT
        d.txn_month,
        d.month_label,
        COUNT(f.txn_id) AS txn_count,
        ROUND(SUM(f.amount_inr), 2) AS net_spend_inr
    FROM fact_expenses f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.txn_month, d.month_label
)
SELECT
    txn_month,
    month_label,
    txn_count,
    net_spend_inr,
    LAG(net_spend_inr) OVER (ORDER BY txn_month) AS prev_month_spend_inr,
    ROUND(net_spend_inr - LAG(net_spend_inr) OVER (ORDER BY txn_month), 2) AS mom_change_inr,
    ROUND(
        (net_spend_inr - LAG(net_spend_inr) OVER (ORDER BY txn_month)) * 100.0
        / NULLIF(LAG(net_spend_inr) OVER (ORDER BY txn_month), 0),
        2
    ) AS mom_change_pct
FROM monthly_totals
ORDER BY txn_month;
-- ORACLE DIFFERENCE: Identical ANSI SQL (WITH + LAG OVER), supported natively in Oracle 9i+ and SQLite 3.25+.

-- @name: q4_refund_gross_net_reconciliation
-- Business Question 4: How significantly do refunds alter net monthly spend compared to gross outflows?
SELECT
    d.txn_month,
    ROUND(SUM(CASE WHEN f.txn_type = 'EXPENSE' THEN f.amount_inr ELSE 0 END), 2) AS gross_outflow_inr,
    ROUND(SUM(CASE WHEN f.txn_type = 'REFUND' THEN ABS(f.amount_inr) ELSE 0 END), 2) AS total_refunds_inr,
    ROUND(SUM(f.amount_inr), 2) AS net_spend_inr,
    SUM(CASE WHEN f.txn_type = 'REFUND' THEN 1 ELSE 0 END) AS refund_txn_count
FROM fact_expenses f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.txn_month
ORDER BY d.txn_month;
-- ORACLE DIFFERENCE: Standard ANSI CASE aggregation works identically in Oracle SQL.

-- @name: q5_cost_optimization_breaches
-- Business Question 5: Which discretionary categories repeatedly hit WARNING or BREACH across months?
WITH monthly_cat_eval AS (
    SELECT
        d.txn_month,
        c.category_name,
        c.is_essential,
        SUM(f.amount_inr) AS net_spend_inr,
        b.monthly_budget_inr,
        CASE
            WHEN SUM(f.amount_inr) * 100.0 / NULLIF(b.monthly_budget_inr, 0) > b.breach_threshold_pct THEN 'BREACH'
            WHEN SUM(f.amount_inr) * 100.0 / NULLIF(b.monthly_budget_inr, 0) >= b.warning_threshold_pct THEN 'WARNING'
            ELSE 'SAFE'
        END AS status
    FROM fact_expenses f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_category c ON f.category_id = c.category_id
    JOIN fact_monthly_budgets b ON b.budget_month = d.txn_month AND b.category_id = c.category_id
    GROUP BY d.txn_month, c.category_name, c.is_essential, b.monthly_budget_inr, b.warning_threshold_pct, b.breach_threshold_pct
)
SELECT
    category_name,
    is_essential,
    SUM(CASE WHEN status = 'BREACH' THEN 1 ELSE 0 END) AS breach_months,
    SUM(CASE WHEN status = 'WARNING' THEN 1 ELSE 0 END) AS warning_months,
    ROUND(AVG(net_spend_inr - monthly_budget_inr), 2) AS avg_monthly_variance_inr
FROM monthly_cat_eval
GROUP BY category_name, is_essential
HAVING SUM(CASE WHEN status IN ('BREACH', 'WARNING') THEN 1 ELSE 0 END) > 0
ORDER BY breach_months DESC, warning_months DESC, avg_monthly_variance_inr DESC;
-- ORACLE DIFFERENCE: In Oracle, ensure non-aggregated expressions in SELECT match GROUP BY exactly; HAVING logic is identical.

-- @name: q6_payment_mode_breakdown
-- Business Question 6: How is INR expenditure distributed across payment modes (UPI, Cards, Cash)?
SELECT
    p.mode_name AS payment_mode,
    COUNT(f.txn_id) AS txn_count,
    ROUND(SUM(CASE WHEN f.txn_type = 'EXPENSE' THEN f.amount_inr ELSE 0 END), 2) AS gross_spend_inr,
    ROUND(SUM(f.amount_inr), 2) AS net_spend_inr,
    ROUND(AVG(CASE WHEN f.txn_type = 'EXPENSE' THEN f.amount_inr END), 2) AS avg_expense_ticket_inr
FROM fact_expenses f
JOIN dim_payment_mode p ON f.payment_mode_id = p.payment_mode_id
GROUP BY p.mode_name
ORDER BY net_spend_inr DESC;
-- ORACLE DIFFERENCE: Replace AVG(CASE ... END) with NULLIF handling if zero rows match; identical syntax in Oracle.

-- @name: q7_month_end_and_uncategorised_audit
-- Business Question 7: How much spend occurs on month-end boundary dates and in uncategorised entries?
SELECT
    d.txn_month,
    SUM(CASE WHEN d.is_month_end_boundary = 1 THEN 1 ELSE 0 END) AS month_end_txn_count,
    ROUND(SUM(CASE WHEN d.is_month_end_boundary = 1 THEN f.amount_inr ELSE 0 END), 2) AS month_end_spend_inr,
    SUM(CASE WHEN f.is_uncategorised = 1 THEN 1 ELSE 0 END) AS uncategorised_txn_count,
    ROUND(SUM(CASE WHEN f.is_uncategorised = 1 THEN f.amount_inr ELSE 0 END), 2) AS uncategorised_spend_inr
FROM fact_expenses f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.txn_month
ORDER BY d.txn_month;
-- ORACLE DIFFERENCE: SQLite uses 0/1 integers for boolean flags; Oracle uses CHAR(1) = 'Y' and LAST_DAY(txn_date) = txn_date for month-end detection.
