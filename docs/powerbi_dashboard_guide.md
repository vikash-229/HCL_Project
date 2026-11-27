# Power BI Desktop: Build and Save `Personal_Expense_Tracker.pbix`

## 1. Load and model the cleaned data

### Load the CSV tables

1. Open **Power BI Desktop** → **Home** → **Get data** → **Text/CSV**.
2. Load `data/clean/clean_expenses.csv`; choose **Transform Data**.
3. In Power Query Editor, use **Home → New Source → Text/CSV** to load `data/clean/monthly_budgets.csv` and `data/clean/categories.csv`.
4. Confirm types: `clean_expenses[txn_date]` = **Date**; INR values = **Decimal Number**; `is_uncategorised`, `is_month_end_boundary`, and `needs_review` = **True/False**. Click **Close & Apply**.
5. Confirm row counts: 193 clean expenses, 36 budgets, and 7 categories.

### Create and mark `DimDate`

1. Go to **Table view** → **Table tools** → **New table**, and enter:

   ```dax
   DimDate =
   ADDCOLUMNS(
       CALENDAR(DATE(2026, 1, 1), DATE(2026, 6, 30)),
       "Year", YEAR([Date]),
       "MonthNumber", MONTH([Date]),
       "MonthKey", FORMAT([Date], "YYYY-MM"),
       "MonthLabel", FORMAT([Date], "MMM YYYY"),
       "IsMonthEnd", [Date] = EOMONTH([Date], 0)
   )
   ```

2. Select `DimDate[MonthLabel]` → **Column tools → Sort by column → MonthKey**.
3. Select **Table tools → Mark as date table → Date** and save. This contiguous calendar is required by the time-intelligence measure.
4. In `monthly_budgets`, choose **Table tools → New column** and create:

   ```dax
   BudgetDate =
   DATE(
       VALUE(LEFT(monthly_budgets[budget_month], 4)),
       VALUE(RIGHT(monthly_budgets[budget_month], 2)),
       1
   )
   ```

   Set `BudgetDate` to **Date**.

### Create the four active relationships

In **Model view**, remove any direct relationship between `clean_expenses` and `monthly_budgets`. Create these **one-to-many (1:*)**, **single-direction**, active relationships:

- `categories[category_name]` (1) → `clean_expenses[category_name]` (*)
- `categories[category_name]` (1) → `monthly_budgets[category_name]` (*)
- `DimDate[Date]` (1) → `clean_expenses[txn_date]` (*)
- `DimDate[Date]` (1) → `monthly_budgets[BudgetDate]` (*)

Both fact tables must be filtered by the shared date and category dimensions.

## 2. Add exactly 10 DAX measures

Create a small `_Measures` table via **Home → Enter data**, name it `_Measures`, load it, then hide its placeholder column in Model view. Select `_Measures` before using **Modeling → New measure**. Add the following ten measures individually:

```dax
Gross Outflow (INR) =
CALCULATE(SUM(clean_expenses[amount_inr]), clean_expenses[txn_type] = "EXPENSE")
```

```dax
Total Refunds (INR) =
CALCULATE(ABS(SUM(clean_expenses[amount_inr])), clean_expenses[txn_type] = "REFUND")
```

```dax
Net Spend (INR) =
SUM(clean_expenses[amount_inr])
```

```dax
Allocated Budget Cap (INR) =
SUM(monthly_budgets[monthly_budget_inr])
```

```dax
Budget Utilization % =
DIVIDE([Net Spend (INR)], [Allocated Budget Cap (INR)], 0)
```

```dax
Budget Variance (INR) =
[Net Spend (INR)] - [Allocated Budget Cap (INR)]
```

```dax
Budget Status =
VAR Util = [Budget Utilization %]
VAR Cap = [Allocated Budget Cap (INR)]
RETURN
SWITCH(
    TRUE(),
    ISBLANK(Cap) || Cap = 0, "Unbudgeted",
    Util > 1.0, "BREACH (>100%)",
    Util >= 0.8, "WARNING (80-100%)",
    "SAFE (<80%)"
)
```

```dax
MoM Net Spend Change (INR) =
VAR PrevMonthSpend =
    CALCULATE([Net Spend (INR)], DATEADD(DimDate[Date], -1, MONTH))
RETURN
    IF(
        ISBLANK(PrevMonthSpend),
        BLANK(),
        [Net Spend (INR)] - PrevMonthSpend
    )
```

```dax
Uncategorised Rate % =
DIVIDE(
    CALCULATE(
        COUNTROWS(clean_expenses),
        clean_expenses[is_uncategorised] = TRUE()
    ),
    COUNTROWS(clean_expenses),
    0
)
```

```dax
Month-End Boundary Spend (INR) =
CALCULATE(
    [Net Spend (INR)],
    clean_expenses[is_month_end_boundary] = TRUE()
)
```

Format INR measures as rupees with two decimals, and percentage measures as percentages. The ten measures are Gross Outflow, Total Refunds, Net Spend, Allocated Budget Cap, Budget Utilization, Budget Variance, Budget Status, MoM Net Spend Change, Uncategorised Rate, and Month-End Boundary Spend.

## 3. Build the three visible report pages

Create and rename three visible pages using the **+** button.

### Page 1 — `Overview`

- Five KPI cards: Net Spend, Allocated Budget Cap, Budget Utilization %, Total Refunds, and MoM Net Spend Change.
- Line chart: `DimDate[MonthLabel]` by `[Net Spend (INR)]`; add a constant line at **₹21,500**.
- Donut chart: `categories[category_name]` by `[Net Spend (INR)]`.
- Clustered column chart: monthly Gross Outflow, Total Refunds, and Net Spend.

### Page 2 — `Category & Spending Analysis`

- Stacked bar: category spend split by `clean_expenses[payment_mode]`.
- Clustered bar: Net Spend by payment mode.
- Line and stacked column combo chart: Month-End Boundary Spend and Uncategorised Rate % by month.
- Transaction table filtered to show `Uncategorised` and `REFUND` records.

### Page 3 — `Budget & Insights`

- Clustered columns: Allocated Budget Cap versus Net Spend by category.
- Matrix: `categories[category_name]` by `DimDate[MonthLabel]`, displaying Budget Utilization % and Budget Status. Apply conditional formatting to utilization/status.
- Bar chart: Budget Variance by category.
- Text box: concise savings actions based on the verified data.

### Sync slicers across the visible pages

Add slicers for `DimDate[MonthLabel]`, `categories[category_name]`, `clean_expenses[payment_mode]`, and `clean_expenses[txn_type]`. For each slicer, open **View → Sync slicers** and check **Sync** for `Overview`, `Category & Spending Analysis`, and `Budget & Insights`. Choose **Visible** on pages where the slicer should appear. Verify that a selection on one page filters visuals on all three.

To add a **Clear all slicers** button, first create a bookmark with all slicers cleared; then add a button and assign that bookmark as its action.

## 4. Add the `Transaction Details` drill-through page

1. Add a fourth page and name it `Transaction Details`.
2. In the **Visualizations → Drill through** field well, add `categories[category_name]` and `DimDate[MonthLabel]`.
3. Add a transaction table with `txn_date`, `txn_id`, `merchant_description`, `category_name`, `payment_mode`, `txn_type`, and `amount_inr`.
4. Add a Back button using **Insert → Buttons → Back**.
5. Right-click the page tab and choose **Hide page**. From a category/month data point, test **right-click → Drill through → Transaction Details** and then use the Back button. The chosen category and month should appear as drill-through filters.

## 5. Format, validate, and save

- Canvas `#F8FAFC`; cards `#FFFFFF` with `#E2E8F0` borders; text `#0F172A`.
- Spend blue `#1D4ED8`, budget gray `#94A3B8`, teal `#0F766E`.
- Pair status colours with text: Safe `#DCFCE7` / `#166534`, Warning `#FEF3C7` / `#92400E`, Breach `#FEE2E2` / `#991B1B`.
- With filters cleared, confirm **Net Spend ₹1,44,176.00**, **Allocated Budget Cap ₹1,29,000.00**, **Budget Utilization 111.76%**, **Total Refunds ₹4,069.00**, **17 breaches**, and **6 warnings**. If the results disagree, check the active date/category relationships and imported data types.
- Choose **File → Save as**, select the project root, and save as **`Personal_Expense_Tracker.pbix`**. Refresh the CSVs and recheck totals before sharing the PBIX.
