# Executive Insights Summary (Jan–Jun 2026)

The analysis uses the verified clean dataset: **204 raw rows, 193 clean rows, and 11 quarantined rows**. Clean transactions contain **₹1,48,245.00 gross outflow** and **₹4,069.00 in 7 refunds**, for **₹1,44,176.00 net spend**. Across the six months the allocated budget cap is ₹1,29,000.00, so net spend is **₹15,176.00 over budget (111.76% utilization)**.

## 1. Category share

- **Rent & Utilities** is the largest category at **₹61,001.00 (42.31%)**, or about ₹10,166.83 per month, against ₹51,000.00 of six-month budget.
- **Shopping & Personal** totals **₹20,713.00 (14.37%)**.
- **Food & Dining** totals **₹19,873.00 (13.78%)**.
- **Groceries** totals **₹18,921.00 (13.12%)**.
- **Subscriptions & Education** totals **₹12,765.00 (8.85%)**; **Transport** totals **₹9,088.00 (6.30%)**.
- Four **Uncategorised** transactions total **₹1,815.00 (1.26%)** and are retained in the net-spend total.

## 2. Monthly trend and reconciliation

February has the highest net spend at **₹26,882.00**, followed by January at ₹25,323.00 and May at ₹24,933.00. April is lowest at **₹20,638.00** and is the only month below the ₹21,500.00 monthly cap. Monthly spending also reaches ₹24,493.00 in March and ₹21,907.00 in June. Python and SQLite monthly totals match with **₹0.00 variance** in every month.

## 3. Budget compliance

The pipeline evaluated 36 budgeted category-month combinations and flagged **17 breaches** (>100%) and **6 warnings** (80%–100%, inclusive).

- Breaches by month: **January 3**, **February 4**, **March 2**, **April 3**, **May 2**, **June 3**.
- Warnings by month: **January 2**, **February 1**, **March 0**, **April 1**, **May 1**, **June 1**.
- **Rent & Utilities** has four breach months and two warning months; it is above the 80% threshold in all six months.
- **Shopping & Personal** breaches in four months, with a peak of **224.80%** in February.
- **Subscriptions & Education** breaches in three months, peaking at **411.50%** in March.
- **Groceries** and **Transport** each breach in three and two months respectively; Food & Dining breaches once.

See `reports/kpis.json` → `alert_details` for the precise category, amount, budget, and utilization for every flagged month.

## 4. Refunds and edge cases

- Seven refunds reduce gross outflow of **₹1,48,245.00** to net spend of **₹1,44,176.00**.
- Eleven clean transactions occur at month-end and total **₹7,195.00** net.
- The cleaner preserved row lineage: **204 raw = 193 clean + 11 quarantined**. The quarantined rows comprise 5 duplicate IDs, 3 invalid/missing dates, and 3 invalid/missing/zero amounts.
- The four generic QR/POS transactions are marked `Uncategorised` rather than excluded from totals.

## 5. Cost-optimization actions

1. **Re-baseline Rent & Utilities.** Current six-month spend is ₹61,001.00 against a ₹51,000.00 cap. A planning cap near **₹10,200 per month** would better reflect the observed average of ₹10,166.83; review actual rent and seasonal utility bills before changing the budget source.
2. **Apply a shopping pause.** Shopping & Personal is ₹20,713.00 against a ₹15,000.00 six-month cap, with four monthly breaches. Deferring non-essential purchases and reviewing the ₹2,500 monthly limit addresses the repeated overages.
3. **Review subscriptions and courses.** Subscriptions & Education totals ₹12,765.00 against a ₹7,200.00 cap; March alone reached ₹4,938.00. Stagger paid courses and cancel unused renewals.
4. **Tag generic payment handles.** Review the ₹1,815.00 in Uncategorised QR/POS transactions so future reports can assign them to reliable spending categories.

All figures above are generated from `data/clean/clean_expenses.csv`, `data/clean/monthly_budgets.csv`, and `reports/kpis.json`.
