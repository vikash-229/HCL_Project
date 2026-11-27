-- SQL*Plus smoke test for sql/01_ddl.sql through sql/04_plsql_budget_check.sql.
-- Run from the project root. 01_ddl.sql drops/recreates project tables, so
-- this runner requires an explicit RESET confirmation before executing it.

SET ECHO ON
SET FEEDBACK ON
SET VERIFY OFF
SET SERVEROUTPUT ON SIZE UNLIMITED
SET PAGESIZE 100
SET LINESIZE 220
SET TRIMSPOOL ON
SET TIMING ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

ACCEPT run_reset CHAR PROMPT 'WARNING: 01_ddl.sql drops/recreates these tables. Type RESET to continue: '

BEGIN
    IF UPPER(TRIM('&run_reset')) <> 'RESET' THEN
        RAISE_APPLICATION_ERROR(-20001, 'Stopped: type RESET to run the destructive DDL script.');
    END IF;
END;
/

SPOOL reports/oracle_verification.log

PROMPT
PROMPT ============================================================
PROMPT 1. Recreate schema: sql/01_ddl.sql
PROMPT ============================================================
@sql/01_ddl.sql

PROMPT
PROMPT ============================================================
PROMPT 2. Seed schema and sample transactions: sql/02_load_data.sql
PROMPT ============================================================
@sql/02_load_data.sql

PROMPT
PROMPT ============================================================
PROMPT 3. Create views and run SQL checks: sql/03_queries_and_views.sql
PROMPT ============================================================
@sql/03_queries_and_views.sql

PROMPT
PROMPT ============================================================
PROMPT 4. Compile and run PL/SQL budget checks: sql/04_plsql_budget_check.sql
PROMPT ============================================================
@sql/04_plsql_budget_check.sql

PROMPT
PROMPT ============================================================
PROMPT Verification summary (02_load_data.sql currently seeds 4 sample facts)
PROMPT ============================================================
SELECT COUNT(*) AS category_count FROM dim_category;
SELECT COUNT(*) AS payment_mode_count FROM dim_payment_mode;
SELECT COUNT(*) AS budget_count FROM monthly_budgets;
SELECT COUNT(*) AS sample_fact_count,
       NVL(SUM(amount_inr), 0) AS sample_net_inr
FROM fact_expenses;

SELECT txn_month,
       COUNT(*) AS sample_txn_count,
       SUM(CASE WHEN txn_type = 'EXPENSE' THEN amount_inr ELSE 0 END) AS gross_outflow_inr,
       SUM(CASE WHEN txn_type = 'REFUND' THEN ABS(amount_inr) ELSE 0 END) AS refunds_inr,
       SUM(amount_inr) AS net_spend_inr
FROM fact_expenses
GROUP BY txn_month
ORDER BY txn_month;

SELECT budget_month, alert_status, COUNT(*) AS category_month_count
FROM budget_alert_log
GROUP BY budget_month, alert_status
ORDER BY budget_month, alert_status;

SELECT object_name, object_type, status
FROM user_objects
WHERE object_name IN (
    'VW_MONTHLY_CATEGORY_SPEND',
    'VW_POWERBI_TRANSACTIONS',
    'SP_CHECK_MONTHLY_BUDGET',
    'TRG_AFTER_EXPENSE_BUDGET_ALERT'
)
ORDER BY object_type, object_name;

SPOOL OFF
PROMPT Log saved to reports/oracle_verification.log
EXIT SUCCESS
