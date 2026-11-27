# Software Requirements Specification (SRS)
**Project:** Personal Expense Tracker and Budget Dashboard  
**Domain:** Banking and Finance (College Students & Young Professionals, INR ₹)  
**Tools:** Microsoft Excel, Python, Oracle SQL & PL/SQL, Power BI

---

## 1. Introduction
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **Personal Expense Tracker and Budget Dashboard**. The system processes raw personal expense exports (UPI, Debit Card, Credit Card, Cash) in INR, cleans and categorises transactions using Python, stores and reconciles monthly totals in an Oracle SQL star schema, executes automated PL/SQL budget-breach checks (80% warning and >100% breach per category), and presents interactive monthly spending insights in Power BI.

---

## 2. Overall Description

### 2.1 Users
- **Primary End User (College Student / Young Professional):** Reviews monthly INR spending by category, monitors budget utilization, and identifies overspending areas to improve savings.
- **Data Analyst / Developer (Project Owner):** Runs the Python cleaning script, manages Oracle SQL/PL/SQL tables and procedures, validates data quality, and maintains the Power BI `.pbix` dashboard.

### 2.2 Assumptions
- Input transaction records are provided as CSV/Excel exports (`data/raw/raw_expenses.csv`, `data/raw/monthly_budgets.csv`) rather than live bank API feeds.
- All monetary values are denominated in Indian Rupees (INR ₹) and budget caps are defined per category per calendar month (`YYYY-MM`).
- Oracle Database (with SQL*Plus / SQL Developer) and Power BI Desktop are available locally for executing scripts and viewing `.pbix` reports.

### 2.3 Constraints
- **Batch Processing Only:** No real-time SMS scraping, live UPI webhooks, or banking OAuth integration.
- **Single-User Scope:** No multi-tenant user authentication or mobile application interface.
- **Fixed Tool Stack:** Data cleaning must run in Python, persistence and threshold checks in Oracle SQL/PL/SQL, and reporting in Power BI and Excel.

---

## 3. Functional Requirements

| ID | Requirement | Priority |
| :--- | :--- | :--- |
| **FR1** | Ingest raw expense and monthly budget CSV files (`raw_expenses.csv`, `monthly_budgets.csv`) via Python and inspect source totals in Excel. | Must Have |
| **FR2** | Clean raw records by removing duplicate `txn_id` entries, trimming extra whitespace, standardizing `payment_mode` and `txn_type` casing, and parsing mixed date formats into `YYYY-MM-DD`. | Must Have |
| **FR3** | Isolate or reject invalid and missing records (e.g., blank dates, non-numeric or zero amounts, impossible dates like `2026-02-30`) and log them in a data-quality report. | Must Have |
| **FR4** | Automatically classify transactions into standardized spending categories (`Rent & Utilities`, `Food & Dining`, `Groceries`, `Transport`, `Shopping & Personal`, `Subscriptions & Education`) using merchant keyword rules. | Must Have |
| **FR5** | Flag unrecognized merchant descriptions as `Uncategorised` (`is_uncategorised = 'Y'`) without dropping them from monthly totals. | Must Have |
| **FR6** | Normalize refund entries (`txn_type = 'REFUND'`) as negative INR amounts so net category spend equals gross outflow minus refunds. | Must Have |
| **FR7** | Group transactions strictly by calendar month (`YYYY-MM`), ensuring month-end boundary dates (`Jan 31`, `Feb 28`, `Mar 31`, `Apr 30`, `May 31`, `Jun 30`) remain in their exact month. | Must Have |
| **FR8** | Store cleaned transactions, dimensions, and monthly budgets in normalized Oracle SQL star-schema tables (`dim_category`, `dim_payment_mode`, `monthly_budgets`, `fact_expenses`, `budget_alert_log`). | Must Have |
| **FR9** | Execute an Oracle PL/SQL stored procedure (`sp_check_monthly_budget`) and trigger that flags `WARNING` at `80%–100%` utilization and `BREACH` above `100%` per category per month. | Must Have |
| **FR10** | Provide Oracle SQL reporting views (`vw_monthly_category_spend`, `vw_powerbi_transactions`) for Power BI consumption. | Should Have |
| **FR11** | Display a Power BI dashboard containing KPI cards, a category spend pie/donut chart, a monthly spend trend line, interactive slicers (Month, Category, Payment Mode), and transaction drill-down. | Must Have |
| **FR12** | Support exporting cleaned CSV data and reproducible synthetic test data generation using a fixed seed (`SEED = 42`). | Could Have |

---

## 4. Non-Functional Requirements

| ID | Requirement | How It Is Measured |
| :--- | :--- | :--- |
| **NFR1** | **Reconciliation Accuracy:** Cleaned data and Oracle SQL aggregates must match the valid source CSV monthly net totals. | Monthly variance query returns `₹0.00` (`0%` discrepancy) across all 6 months (`2026-01` to `2026-06`). |
| **NFR2** | **Categorisation Completeness:** Rule-based Python classifier must accurately map known merchants. | `100%` of known merchant test cases categorized correctly; `100%` of unknown merchants explicitly tagged `Uncategorised`. |
| **NFR3** | **Pipeline Execution Performance:** Python cleaning script and Oracle PL/SQL budget check must run quickly for student-scale datasets. | Full Python ETL completes in `< 3 seconds` for 200+ rows; PL/SQL procedure completes in `< 2 seconds` per month. |
| **NFR4** | **Reproducibility:** Synthetic dataset generation and cleaning outputs must be deterministic across repeated runs. | Re-running `generate_synthetic_data.py` (`SEED = 42`) and `expense_categoriser.py` produces byte-identical row counts and totals. |
| **NFR5** | **Data Integrity & Constraints:** Database schema must prevent invalid types, duplicate primary keys, and negative budget caps. | Oracle DDL `CHECK`, `PRIMARY KEY`, and `UNIQUE` constraints block 100% of malformed inserts during SQL load testing. |
| **NFR6** | **Dashboard Responsiveness & Clarity:** Power BI visuals must filter cleanly without overlapping labels or ambiguous statuses. | Power BI slicers update visuals in `< 1 second`, and status indicators pair colors with explicit text (`SAFE`, `WARNING`, `BREACH`). |

---

## 5. Data Requirements
- **Source Files:** `categories.csv` (7 rows), `monthly_budgets.csv` (36 rows), and `raw_expenses.csv` (204 synthetic rows / 86 cleaned baseline rows) in UTF-8 CSV format.
- **Required Fields:** `txn_id` (unique string), `txn_date` (`YYYY-MM-DD`), `merchant_description` (non-empty string), `payment_mode` (`UPI`, `Debit Card`, `Credit Card`, `Cash`), `txn_type` (`EXPENSE` or `REFUND`), `amount_inr` (`DECIMAL(10,2)`), and `category_name`.
- **Data-Quality Handling:** The pipeline must detect and resolve/log 4 anomaly classes: exact duplicates, missing values (`txn_date`, `payment_mode`, `amount_inr`), invalid values (negative expenses, positive refunds, invalid calendar dates, `0.00` or `"N/A"` amounts), and inconsistent text (mixed casing, extra spaces, non-ISO date strings).
- **Retention & Lineage:** Raw CSV files remain unmodified in `data/raw/`; cleaned outputs and audit summaries are stored separately for full traceability.

---

## 6. Acceptance Criteria
1. **Monthly Totals Match Source:** Excel source sums, Python cleaned totals, Oracle SQL views (`vw_monthly_category_spend`), and Power BI KPI cards reconcile with **₹0.00 variance** for every month.
2. **PL/SQL Budget Breach Flagged:** Executing `sp_check_monthly_budget` accurately logs `WARNING` for categories between `80.00%` and `100.00%` utilization and `BREACH` for categories `> 100.00%`.
3. **Edge-Case Test Cases Pass:** Uncategorised expenses, negative refund entries, and month-end boundary dates (`LAST_DAY`) are all verified in both Python and Oracle SQL audit queries.
4. **Power BI Dashboard Complete:** The `.pbix` report displays a category pie chart, monthly spend trend line, budget status matrix, working slicers, and category-to-transaction drill-down.
