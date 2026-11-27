# Data Dictionary (`data/raw/`)

Data dictionary covering `categories.csv`, `monthly_budgets.csv`, and `raw_expenses.csv` (ready to copy and paste into Excel).

| table | column | type | description | example/rule |
| :--- | :--- | :--- | :--- | :--- |
| categories | category_id | INT | Unique numeric identifier for each expense category (Primary Key) | `1` (Non-null, unique integer >= 1) |
| categories | category_name | VARCHAR(50) | Standardized spending category label | `Rent & Utilities` (Must be unique, title-cased) |
| categories | is_essential | CHAR(1) | Indicates whether the category is a core living necessity | `Y` (Allowed values: `Y` or `N`) |
| monthly_budgets | budget_id | VARCHAR(10) | Unique identifier for each monthly category budget record (Primary Key) | `BDG001` (Pattern `BDG` + 3-digit zero-padded number) |
| monthly_budgets | budget_month | VARCHAR(7) | Target calendar month for the budget cap | `2026-01` (Format `YYYY-MM`, unique per category) |
| monthly_budgets | category_name | VARCHAR(50) | Category governed by the budget cap (maps to `categories`) | `Food & Dining` (Must exist in `categories.category_name`) |
| monthly_budgets | monthly_budget_inr | DECIMAL(10,2) | Maximum monthly spend allowance in Indian Rupees (INR) | `4500.00` (Numeric >= 0.00) |
| monthly_budgets | warning_threshold_pct | DECIMAL(5,2) | Utilization percentage that triggers a PL/SQL `WARNING` alert | `80.00` (Default 80.00%; `>= 80%` and `<= 100%` = WARNING) |
| monthly_budgets | breach_threshold_pct | DECIMAL(5,2) | Utilization percentage above which a PL/SQL `BREACH` alert triggers | `100.00` (Default 100.00%; `> 100%` = BREACH) |
| raw_expenses | txn_id | VARCHAR(20) | Transaction reference identifier (Primary Key after deduplication) | `TXN0001` (Pattern `TXN` + 4 digits; duplicate IDs quarantined during cleaning) |
| raw_expenses | txn_date | DATE | Calendar date on which the transaction occurred | `2026-01-03` (Standardize mixed formats to `YYYY-MM-DD`; quarantine invalid or null dates) |
| raw_expenses | merchant_description | VARCHAR(120) | Raw merchant or narration text from UPI/bank/card export | `PG HOSTEL RENT 2026-01` (Trim extra spaces, uppercase for keyword matching) |
| raw_expenses | payment_mode | VARCHAR(30) | Payment channel used for the transaction | `UPI` (Standardize variants to `UPI`, `Debit Card`, `Credit Card`, `Cash`; impute blanks as `Unknown`) |
| raw_expenses | txn_type | VARCHAR(10) | Direction of cash flow (outflow vs. reversal) | `EXPENSE` (Uppercase allowed values: `EXPENSE` or `REFUND`) |
| raw_expenses | amount_inr | DECIMAL(10,2) | Transaction value in Indian Rupees (INR) | `7500.00` (`EXPENSE` > `0`; `REFUND` normalized to `< 0`; quarantine `0`, `N/A`, or null) |
| raw_expenses | raw_category | VARCHAR(50) | Optional pre-assigned category in raw export (nullable) | `Rent & Utilities` (If blank, Python assigns via keyword rules or tags `Uncategorised`) |
| raw_expenses | notes | VARCHAR(250) | Free-text memo or test-case annotation (nullable) | `Monthly accommodation rent` (Optional text; max 250 characters) |
