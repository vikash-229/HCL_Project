# Project Synopsis: Personal Expense Tracker and Budget Dashboard

**Domain:** Banking and Finance | **Target User:** College Students & Young Professionals (INR)

---

## 1. Problem
College students and young professionals in India make daily payments through UPI, cards, and cash, which makes it hard to track INR spending and spot overspending before the month ends. Raw expense files often contain uncategorised entries, refunds, and month-end boundary dates that cause errors in manual tracking. This project builds an automated pipeline using Excel, Python, Oracle SQL/PL/SQL, and Power BI to clean expenses, check category budgets (80% warning and >100% breach), and show clear monthly spending insights.

## 2. Objectives
- **Clean & Categorise Data:** Use Python to clean raw expense records, handle refunds and uncategorised items, and assign 100% of valid transactions to clear spending categories.
- **Store & Reconcile Totals:** Load the cleaned dataset into SQLite and validate monthly net totals against Python with zero variance, including month-end boundary dates. Oracle scripts define and smoke-test the corresponding schema and budget logic.
- **Automate Budget Checks:** Create a PL/SQL routine that checks monthly spending per category and flags a **Warning** at 80%–100% usage and a **Breach** above 100%.
- **Visualize Insights:** Build an interactive Power BI dashboard showing monthly spend trends, category share, and budget alerts that match Oracle SQL views.

## 3. Scope (In / Out)
**In Scope:**
- Cleaning and categorising historical expense CSV/Excel data in INR using Python.
- Designing Oracle tables, views, and a PL/SQL budget-check procedure (80% warning, >100% breach).
- Testing edge cases: uncategorised expenses, refund entries, and month-end boundary dates.
- Building a Power BI dashboard with category pie charts, trend lines, slicers, and drill-downs.

**Out of Scope:**
- Live bank API integration or automatic real-time SMS/UPI reading.
- Stock market, mutual fund, tax, or loan portfolio management.
- Mobile app development or multi-user login authentication.

## 4. Data Source
A self-generated personal expense dataset in CSV format (`data/raw/raw_expenses.csv` and `data/raw/monthly_budgets.csv`) containing 204 raw transaction rows across 6 months (Jan–Jun 2026). The cleaning pipeline retains 193 valid rows and quarantines 11 anomalies, with row conservation and Python-to-SQL monthly reconciliation verified. Transactions include date, merchant description, payment mode, INR amount, transaction type (EXPENSE/REFUND), and monthly category budget caps.

## 5. Tools
- **Microsoft Excel:** Initial data inspection, manual monthly total checks, and data-quality review.
- **Python:** Data cleaning, refund handling, and automated expense categorisation (`python/expense_categoriser.py`).
- **Oracle SQL & PL/SQL:** Star-schema database design, SQL views, and automated budget-breach checking (`sql/01_ddl.sql` to `sql/04_plsql_budget_check.sql`).
- **Power BI:** Interactive dashboard (`.pbix`) with KPI cards, pie charts, trend lines, slicers, and drill-downs.

## 6. Deliverables
- Problem statement, KPI definitions, and ER / star-schema diagram
- Python cleaning & categorisation script and data-quality report
- Oracle SQL scripts (DDL, load, queries, views) and PL/SQL budget-check script
- Power BI dashboard (`.pbix`) specification with slicers and drill-down
- Insights summary, README, GitHub repository, and demo video

## 7. 6-Week Plan

| Week | Phase | Key Activities & Milestones |
| :--- | :--- | :--- |
| **Week 1** | Planning & Data Prep | Finalize problem statement, KPIs, and budget limits; prepare/inspect sample CSV in Excel. |
| **Week 2** | Python Cleaning | Write Python script to clean dates/amounts, handle refunds, and categorise expenses; create data-quality report. |
| **Week 3** | Database Design | Draw ER/star-schema diagram; create Oracle SQL tables and load cleaned data. |
| **Week 4** | SQL & PL/SQL Logic | Write reconciliation queries, SQL views, and PL/SQL budget check (80% warning / >100% breach); run test cases. |
| **Week 5** | Power BI Dashboard | Connect Power BI to Oracle/cleaned data; build category pie chart, trend line, slicers, and drill-downs. |
| **Week 6** | Testing & Handover | Verify 100% total match across Excel, Oracle, and Power BI; write insights summary, README, push to GitHub, and record demo video. |

## 8. Expected Outcome
A complete, verified Personal Expense Tracker and Budget Dashboard that turns raw daily spending records into accurate monthly insights. It automatically catches budget warnings and breaches, handles tricky cases like refunds and month-end dates cleanly, and helps students or young professionals identify top spending areas to save money every month.
