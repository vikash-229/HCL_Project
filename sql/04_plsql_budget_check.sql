-- ============================================================================
-- 04_plsql_budget_check.sql
-- Personal Expense Tracker and Budget Dashboard
-- PL/SQL Budget Check Procedure (80% Warning / >100% Breach) & Trigger
-- ============================================================================

SET SERVEROUTPUT ON;

-- 1. Stored Procedure: Evaluate Monthly Category Spend & Log Alerts
CREATE OR REPLACE PROCEDURE sp_check_monthly_budget (
    p_budget_month IN VARCHAR2
) AS
    CURSOR c_spend IS
        SELECT
            c.category_name,
            NVL(SUM(f.amount_inr), 0) AS net_spend_inr,
            b.monthly_budget_inr,
            b.warning_threshold_pct,
            b.breach_threshold_pct
        FROM monthly_budgets b
        JOIN dim_category c
          ON b.category_id = c.category_id
        LEFT JOIN fact_expenses f
          ON f.category_id = b.category_id
         AND f.txn_month = b.budget_month
        WHERE b.budget_month = p_budget_month
        GROUP BY
            c.category_name,
            b.monthly_budget_inr,
            b.warning_threshold_pct,
            b.breach_threshold_pct
        ORDER BY c.category_name;

    v_util_pct  NUMBER(6, 2);
    v_variance  NUMBER(10, 2);
    v_status    VARCHAR2(15);
BEGIN
    -- Clear previous audit log entries for the target month before re-checking
    DELETE FROM budget_alert_log WHERE budget_month = p_budget_month;

    DBMS_OUTPUT.PUT_LINE('=== PL/SQL Budget Check Report for ' || p_budget_month || ' ===');

    FOR rec IN c_spend LOOP
        IF rec.monthly_budget_inr > 0 THEN
            v_util_pct := ROUND((rec.net_spend_inr / rec.monthly_budget_inr) * 100, 2);
        ELSE
            v_util_pct := 0;
        END IF;

        v_variance := rec.net_spend_inr - rec.monthly_budget_inr;

        IF v_util_pct > rec.breach_threshold_pct THEN
            v_status := 'BREACH';
        ELSIF v_util_pct >= rec.warning_threshold_pct THEN
            v_status := 'WARNING';
        ELSE
            v_status := 'SAFE';
        END IF;

        INSERT INTO budget_alert_log (
            budget_month, category_name, net_spend_inr,
            budget_cap_inr, utilization_pct, variance_inr, alert_status
        ) VALUES (
            p_budget_month, rec.category_name, rec.net_spend_inr,
            rec.monthly_budget_inr, v_util_pct, v_variance, v_status
        );

        IF v_status IN ('WARNING', 'BREACH') THEN
            DBMS_OUTPUT.PUT_LINE(
                RPAD(v_status, 8) || ' | ' ||
                RPAD(rec.category_name, 26) || ' | Spend: INR ' ||
                TO_CHAR(rec.net_spend_inr, '99,990.00') || ' / Cap: INR ' ||
                TO_CHAR(rec.monthly_budget_inr, '99,990.00') || ' (' || v_util_pct || '%)'
            );
        END IF;
    END LOOP;

    COMMIT;
END sp_check_monthly_budget;
/

-- 2. Execute Check Across All 6 Months
BEGIN
    sp_check_monthly_budget('2026-01');
    sp_check_monthly_budget('2026-02');
    sp_check_monthly_budget('2026-03');
    sp_check_monthly_budget('2026-04');
    sp_check_monthly_budget('2026-05');
    sp_check_monthly_budget('2026-06');
END;
/

-- 3. Trigger: Automatically Re-Evaluate Category Status After New Expense Insert/Update
CREATE OR REPLACE TRIGGER trg_after_expense_budget_alert
AFTER INSERT OR UPDATE ON fact_expenses
FOR EACH ROW
DECLARE
    PRAGMA AUTONOMOUS_TRANSACTION;
    v_cat_name    VARCHAR2(50);
    v_budget_cap  NUMBER(10, 2);
    v_net_spend   NUMBER(10, 2);
    v_util_pct    NUMBER(6, 2);
    v_status      VARCHAR2(15);
BEGIN
    SELECT category_name INTO v_cat_name
    FROM dim_category WHERE category_id = :NEW.category_id;

    BEGIN
        SELECT monthly_budget_inr INTO v_budget_cap
        FROM monthly_budgets
        WHERE budget_month = TO_CHAR(:NEW.txn_date, 'YYYY-MM')
          AND category_id = :NEW.category_id;
    EXCEPTION
        WHEN NO_DATA_FOUND THEN
            RETURN;
    END;

    SELECT NVL(SUM(amount_inr), 0) + :NEW.amount_inr INTO v_net_spend
    FROM fact_expenses
    WHERE txn_month = TO_CHAR(:NEW.txn_date, 'YYYY-MM')
      AND category_id = :NEW.category_id
      AND txn_id <> :NEW.txn_id;

    v_util_pct := ROUND((v_net_spend / v_budget_cap) * 100, 2);

    IF v_util_pct > 100 THEN
        v_status := 'BREACH';
    ELSIF v_util_pct >= 80 THEN
        v_status := 'WARNING';
    ELSE
        v_status := 'SAFE';
    END IF;

    IF v_status IN ('WARNING', 'BREACH') THEN
        INSERT INTO budget_alert_log (
            budget_month, category_name, net_spend_inr,
            budget_cap_inr, utilization_pct, variance_inr, alert_status
        ) VALUES (
            TO_CHAR(:NEW.txn_date, 'YYYY-MM'), v_cat_name, v_net_spend,
            v_budget_cap, v_util_pct, v_net_spend - v_budget_cap, v_status
        );
        COMMIT;
    END IF;
END trg_after_expense_budget_alert;
/
