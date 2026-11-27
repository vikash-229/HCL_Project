-- ============================================================================
-- 02_load_data.sql
-- Personal Expense Tracker and Budget Dashboard
-- Seed Dimension Tables, Monthly Budgets, and Sample Fact Load
-- Note: Bulk load from data/cleaned_expenses.csv can use SQL*Loader or
-- SQL Developer Import Wizard into FACT_EXPENSES.
-- ============================================================================

-- 1. Populate dim_category
INSERT INTO dim_category (category_name, is_essential) VALUES ('Rent & Utilities', 'Y');
INSERT INTO dim_category (category_name, is_essential) VALUES ('Food & Dining', 'N');
INSERT INTO dim_category (category_name, is_essential) VALUES ('Groceries', 'Y');
INSERT INTO dim_category (category_name, is_essential) VALUES ('Transport', 'Y');
INSERT INTO dim_category (category_name, is_essential) VALUES ('Shopping & Personal', 'N');
INSERT INTO dim_category (category_name, is_essential) VALUES ('Subscriptions & Education', 'N');
INSERT INTO dim_category (category_name, is_essential) VALUES ('Uncategorised', 'N');

-- 2. Populate dim_payment_mode
INSERT INTO dim_payment_mode (mode_name) VALUES ('UPI');
INSERT INTO dim_payment_mode (mode_name) VALUES ('Debit Card');
INSERT INTO dim_payment_mode (mode_name) VALUES ('Credit Card');
INSERT INTO dim_payment_mode (mode_name) VALUES ('Cash');

-- 3. Populate monthly_budgets (Jan 2026 - Jun 2026)
DECLARE
    TYPE t_month_arr IS VARRAY(6) OF VARCHAR2(7);
    v_months t_month_arr := t_month_arr('2026-01','2026-02','2026-03','2026-04','2026-05','2026-06');
BEGIN
    FOR i IN 1 .. v_months.COUNT LOOP
        INSERT INTO monthly_budgets (budget_month, category_id, monthly_budget_inr, warning_threshold_pct, breach_threshold_pct)
        SELECT v_months(i), category_id,
               CASE category_name
                   WHEN 'Rent & Utilities' THEN 8500
                   WHEN 'Food & Dining' THEN 4500
                   WHEN 'Groceries' THEN 3000
                   WHEN 'Transport' THEN 1800
                   WHEN 'Shopping & Personal' THEN 2500
                   WHEN 'Subscriptions & Education' THEN 1200
               END,
               80.00, 100.00
        FROM dim_category
        WHERE category_name <> 'Uncategorised';
    END LOOP;
    COMMIT;
END;
/

-- 4. Sample Key Test Case Rows (Full 86 rows loaded from data/cleaned_expenses.csv)
-- Test Case A: Standard expense & refund pair
INSERT INTO fact_expenses (txn_id, txn_date, merchant_description, category_id, payment_mode_id, txn_type, amount_inr, is_uncategorised, is_month_end_boundary, notes)
VALUES (
    'TXN009', DATE '2026-01-18', 'AMAZON WIRELESS MOUSE',
    (SELECT category_id FROM dim_category WHERE category_name = 'Shopping & Personal'),
    (SELECT payment_mode_id FROM dim_payment_mode WHERE mode_name = 'Credit Card'),
    'EXPENSE', 1299.00, 'N', 'N', 'Laptop accessory'
);

INSERT INTO fact_expenses (txn_id, txn_date, merchant_description, category_id, payment_mode_id, txn_type, amount_inr, is_uncategorised, is_month_end_boundary, notes)
VALUES (
    'TXN010', DATE '2026-01-20', 'AMAZON REFUND MOUSE',
    (SELECT category_id FROM dim_category WHERE category_name = 'Shopping & Personal'),
    (SELECT payment_mode_id FROM dim_payment_mode WHERE mode_name = 'Credit Card'),
    'REFUND', -1299.00, 'N', 'N', 'Returned defective mouse'
);

-- Test Case B: Month-end boundary date (31-Jan-2026)
INSERT INTO fact_expenses (txn_id, txn_date, merchant_description, category_id, payment_mode_id, txn_type, amount_inr, is_uncategorised, is_month_end_boundary, notes)
VALUES (
    'TXN015', DATE '2026-01-31', 'ZOMATO MONTH END TREAT',
    (SELECT category_id FROM dim_category WHERE category_name = 'Food & Dining'),
    (SELECT payment_mode_id FROM dim_payment_mode WHERE mode_name = 'UPI'),
    'EXPENSE', 1150.00, 'N', 'Y', 'Month-end boundary date'
);

-- Test Case C: Uncategorised expense on month-end boundary
INSERT INTO fact_expenses (txn_id, txn_date, merchant_description, category_id, payment_mode_id, txn_type, amount_inr, is_uncategorised, is_month_end_boundary, notes)
VALUES (
    'TXN016', DATE '2026-01-31', 'LOCAL VENDOR QR 9821',
    (SELECT category_id FROM dim_category WHERE category_name = 'Uncategorised'),
    (SELECT payment_mode_id FROM dim_payment_mode WHERE mode_name = 'UPI'),
    'EXPENSE', 380.00, 'Y', 'Y', 'Uncategorised merchant test case'
);

COMMIT;
