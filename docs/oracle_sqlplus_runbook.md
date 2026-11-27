# Oracle SQL*Plus Verification and Screenshot Runbook

The runner `sql/00_verify_and_spool.sql` executes `sql/01_ddl.sql` through `sql/04_plsql_budget_check.sql`, prints object/data checks, and spools the session to `reports/oracle_verification.log`.

## Run from the project root

1. Ensure Oracle SQL*Plus is installed and your Oracle service/TNS alias is reachable.
2. Open Command Prompt or PowerShell at the project root and run:

   ```text
   sqlplus -L YOUR_USERNAME@YOUR_TNS_ALIAS @sql\00_verify_and_spool.sql
   ```

   SQL*Plus prompts for your password. Do not put credentials in the command or project files.
3. The runner explicitly drops and recreates the project tables because `01_ddl.sql` contains destructive `DROP TABLE` statements. Type `RESET` only if you intend to replace those tables; any other response stops the run.
4. Review the counts and status output in the terminal, then open `reports/oracle_verification.log` to review the complete captured output.

## Capture screenshots

After the run finishes, use **Win + Shift + S** to capture the SQL*Plus terminal showing the script sections, PL/SQL `DBMS_OUTPUT`, and verification queries. Save the image as `reports/oracle_verification.png`. If the output spans multiple screens, capture separate labelled screenshots rather than omitting sections. The spool log is the complete text record; the screenshot is a visual record of the run.

## Important data-scope note

The current `sql/02_load_data.sql` inserts the seven categories, 36 monthly budgets, and **4 sample expense rows**. Despite its comment mentioning a full dataset, it does not bulk-load the 193 cleaned transactions. Therefore this runner verifies the Oracle DDL, views, procedure, trigger, and sample-data smoke test; its Oracle totals are not the full-project KPI totals. The authoritative full-data reconciliation currently verified by `tests/test_pipeline.py` is Python versus SQLite: **₹1,44,176.00 net spend**, with zero monthly variance.
