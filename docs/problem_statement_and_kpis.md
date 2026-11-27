# Problem Statement, Measurable Objectives, Business Questions & KPI Definitions

## 1. Problem Statement (3 Sentences)
College students and young professionals in India frequently make fragmented daily payments across UPI, debit cards, and cash without structured tracking, making it difficult to monitor INR expenditure or detect overspending before the end of the month. Raw transaction records from expense CSV exports often contain uncategorised merchant entries, refund reversals, and month-end boundary dates that distort manual summaries and lead to inaccurate budget tracking. This project develops an end-to-end Banking and Finance analytics solution using Python for automated expense cleaning and categorisation, Oracle SQL and PL/SQL for normalized storage and automated 80% warning and 100% breach budget checks, and Power BI for interactive monthly spend and category variance analysis.

---

## 2. 4 Measurable Objectives
1. **Automated Python Cleaning & Categorisation:** Build a Python pipeline to clean the expense CSV, standardize date/currency formats, and assign **100% of valid transactions** to standardized INR spending categories while explicitly isolating uncategorised entries and refund offsets in a data-quality log.
2. **Oracle Data Modeling & Total Reconciliation:** Load cleaned transactions into normalized Oracle SQL tables and achieve **100% INR reconciliation (₹0.00 variance)** between source CSV monthly net totals and Oracle SQL monthly aggregates, including strict handling of month-end boundary dates.
3. **PL/SQL Budget Breach Detection:** Implement a PL/SQL budget-check routine that evaluates category-level monthly utilization against predefined INR limits and accurately flags **100% of test cases** with a `WARNING` status at **80%–100% utilization** and a `BREACH` status above **100% utilization**.
4. **Interactive Power BI Reporting:** Build a Power BI dashboard containing a category spend pie chart, a monthly spend trend line, budget-status indicators, and interactive slicers/drill-downs whose displayed totals match Oracle SQL views with **100% accuracy**.

---

## 3. 5 Business Questions the Project Must Answer
1. **Category Share:** Which expense categories (such as Food, Rent/Utilities, Groceries, Transport, Shopping, and Subscriptions) account for the highest proportion of total monthly INR spend for a college student or young professional?
2. **Budget Compliance & Threshold Alerts:** Which categories triggered the **80% warning** or exceeded the **100% breach** threshold each month, and what is the exact INR variance against their allocated monthly cap?
3. **Temporal Spend Patterns:** How does total net monthly expenditure trend over time, and do spending spikes consistently occur around specific periods such as month-start bills or month-end boundary dates?
4. **Net vs. Gross Spend Reconciliation:** How significantly do refund entries and previously uncategorised transactions affect net monthly category totals compared to raw gross outflows?
5. **Cost-Optimization Priorities:** Which top discretionary categories show repeated budget warnings or breaches across multiple months, offering the highest realistic INR savings potential?

---

## 4. KPI Definitions

| KPI Name | Formula | Granularity | Target / Threshold |
| :--- | :--- | :--- | :--- |
| **Gross Outflow (INR)** | `SUM(amount_inr) WHERE txn_type = 'EXPENSE'` | Month / Category | Tracked baseline |
| **Total Refunds (INR)** | `SUM(ABS(amount_inr)) WHERE txn_type = 'REFUND'` | Month / Category | Deducted from Gross |
| **Net Spend (INR)** | `SUM(amount_inr)` (Expenses + negative Refunds) | Month / Category | Must match source CSV (`₹0.00` variance) |
| **Budget Utilization (%)** | `(Net Spend / Monthly Budget Cap) * 100` | Month / Category | `< 80%` Safe · `80%–100%` Warning · `> 100%` Breach |
| **Budget Variance (INR)** | `Net Spend - Monthly Budget Cap` | Month / Category | `<= ₹0` (within cap) |
| **Uncategorised Rate (%)** | `(Uncategorised Txns / Total Txns) * 100` | Dataset / Month | `< 5%` (flagged for review) |
