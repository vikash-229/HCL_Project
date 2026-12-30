# Data-Quality & Monthly Reconciliation Report

**Source:** `data/raw/raw_expenses.csv`  
**Cleaning pipeline:** `python/clean_data_pipeline.py`  
**Quality log:** `data/clean/data_quality_log.csv`  
**Validation results:** `reports/test_results.csv`

## 1. Row conservation and quality checks

| Measure | Result |
| :--- | ---: |
| Raw transaction rows | 204 |
| Clean transaction rows | 193 |
| Quarantined rows | 11 |
| Row-conservation check | 204 = 193 + 11 |
| Clean net spend | ₹1,44,176.00 |
| Gross outflow | ₹1,48,245.00 |
| Refunds (7 transactions) | ₹4,069.00 |
| Budget-breach events | 17 |
| Budget-warning events | 6 |

The pipeline quarantined **5 duplicate transaction IDs**, **3 missing or invalid dates**, and **3 missing, non-numeric, or zero amounts**. Its audit log also records text normalization, 2 missing payment modes imputed as `Unknown`, 4 mixed-format dates parsed, 2 sign corrections, 118 blank-category rows assigned by merchant rules, and 4 transactions retained as `Uncategorised`.

The 4 uncategorised transactions total **₹1,815.00** (2.07% of clean transactions). They remain included in net spend rather than being dropped. Eleven clean transactions fall on month-end dates and total **₹7,195.00** net.

## 2. Monthly net-spend reconciliation

Python KPI totals and SQLite totals reconcile with **₹0.00 variance** for every month. The monthly budget cap is ₹21,500.00.

| Month | Clean rows | Gross outflow | Refunds | Net spend | Budget cap | Net less cap |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-01 | 32 | ₹25,973.00 | ₹650.00 | ₹25,323.00 | ₹21,500.00 | ₹3,823.00 |
| 2026-02 | 31 | ₹27,532.00 | ₹650.00 | ₹26,882.00 | ₹21,500.00 | ₹5,382.00 |
| 2026-03 | 33 | ₹24,843.00 | ₹350.00 | ₹24,493.00 | ₹21,500.00 | ₹2,993.00 |
| 2026-04 | 32 | ₹22,027.00 | ₹1,389.00 | ₹20,638.00 | ₹21,500.00 | -₹862.00 |
| 2026-05 | 33 | ₹25,313.00 | ₹380.00 | ₹24,933.00 | ₹21,500.00 | ₹3,433.00 |
| 2026-06 | 32 | ₹22,557.00 | ₹650.00 | ₹21,907.00 | ₹21,500.00 | ₹407.00 |
| **Total** | **193** | **₹1,48,245.00** | **₹4,069.00** | **₹1,44,176.00** | **₹1,29,000.00** | **₹15,176.00** |

The budget variance column is net spend less budget cap; the Python-to-SQL reconciliation variance is **₹0.00** in all six months.

## 3. Validation results

All seven tests in `reports/test_results.csv` passed:

- No duplicate transaction, budget, or category keys in the clean/reference tables.
- No missing required fields and no invalid dates, amount signs, or budget thresholds.
- Python and SQLite net totals match: **₹1,44,176.00**, with zero monthly mismatches.
- No orphaned date, category, payment-mode, or budget-category references.
- Row conservation holds: **204 raw = 193 clean + 11 quarantined**.
- The Streamlit dashboard reloads cleaned CSV contents when the files are regenerated.

## 4. Budget alerts

Across 36 budgeted category-month evaluations, the KPI run recorded **17 BREACH** events (>100% utilization) and **6 WARNING** events (80%–100%, inclusive). Thirteen evaluations were `SAFE`. Detailed category-month amounts and percentages are in `reports/kpis.json`.

## 5. Reproducibility

From the project root, run:

```powershell
python python\clean_data_pipeline.py
python python\run_sqlite_pipeline.py
python python\generate_kpis_and_charts.py
python tests\test_pipeline.py
```

The cleaning log, quarantined records, SQLite query outputs, KPI JSON, charts, and test CSV are regenerated from the files under `data/raw/`.
