# Excel Power Query, Pivot Tables & Dashboard Guide

Build `Personal_Expense_Tracker.xlsx` from the source files in `data/raw/`. The query rules below mirror the Python cleaning sequence: duplicate IDs first, then invalid dates, then invalid/zero amounts. Rows are retained in a quarantine query rather than silently discarded.

## 1. Create the workbook queries

In Excel, choose **Data → Get Data → From Other Sources → Blank Query**, open **Advanced Editor**, paste the code for each query below, and name it exactly as shown. Create `pProjectFolder` first as a blank query whose formula is:

```powerquery
= "C:\path\to\personal-expense-tracker-and-budget-dashboard"
```

Replace the sample path with the absolute project folder on your computer. In **Query Properties**, disable load for `pProjectFolder`, `fxParseDate`, `Raw_Expenses`, `Expense_Audit`, and `Categories`. Load `Clean_Expenses`, `Quarantined_QA`, and `Monthly_Budgets` as Excel tables named exactly as their queries.

### Query: `Raw_Expenses`

```powerquery
let
    Source = Csv.Document(
        File.Contents(pProjectFolder & "\data\raw\raw_expenses.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    AsText = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"txn_id", type text},
            {"txn_date", type text},
            {"merchant_description", type text},
            {"payment_mode", type text},
            {"txn_type", type text},
            {"amount_inr", type text},
            {"raw_category", type text},
            {"notes", type text}
        },
        "en-US"
    )
in
    AsText
```

### Function query: `fxParseDate`

```powerquery
(value as any) as nullable date =>
let
    DateText = if value = null then "" else Text.Trim(Text.From(value)),
    Formats = {"yyyy-MM-dd", "dd/MM/yyyy", "dd-MMM-yyyy", "yyyy/MM/dd"},
    Candidates = List.Transform(
        Formats,
        (fmt) => try Date.FromText(DateText, [Format = fmt, Culture = "en-US"]) otherwise null
    ),
    Parsed = List.First(List.RemoveNulls(Candidates), null)
in
    Parsed
```

### Query: `Expense_Audit`

This query returns a record containing both final tables. It uses first occurrence of each `txn_id` as the retained row, then partitions invalid dates and invalid amounts in the same order as the Python pipeline.

```powerquery
let
    RawColumns = Table.ColumnNames(Raw_Expenses),
    TrimmedID = Table.TransformColumns(
        Raw_Expenses,
        {{"txn_id", each if _ = null then "" else Text.Trim(Text.From(_)), type text}}
    ),
    Indexed = Table.AddIndexColumn(TrimmedID, "__row", 0, 1, Int64.Type),
    FirstRows = Table.Group(
        Indexed,
        {"txn_id"},
        {{"first_row", each List.Min([__row]), Int64.Type}}
    ),
    JoinedFirstRows = Table.NestedJoin(
        Indexed, {"txn_id"}, FirstRows, {"txn_id"}, "__first", JoinKind.LeftOuter
    ),
    ExpandedFirstRows = Table.ExpandTableColumn(
        JoinedFirstRows, "__first", {"first_row"}, {"first_row"}
    ),
    DuplicateRows = Table.SelectRows(ExpandedFirstRows, each [__row] > [first_row]),
    UniqueRows = Table.SelectRows(ExpandedFirstRows, each [__row] = [first_row]),

    NormalizeSpace = (value as any) as text =>
        if value = null then "" else
            Text.Combine(
                List.Select(
                    Text.SplitAny(
                        Text.Trim(Text.Clean(Text.From(value))),
                        " #(tab)#(cr)#(lf)"
                    ),
                    each _ <> ""
                ),
                " "
            ),
    CategoryMap = [
        #"RENT & UTILITIES" = "Rent & Utilities",
        #"FOOD & DINING" = "Food & Dining",
        GROCERIES = "Groceries",
        TRANSPORT = "Transport",
        #"SHOPPING & PERSONAL" = "Shopping & Personal",
        #"SUBSCRIPTIONS & EDUCATION" = "Subscriptions & Education",
        UNCATEGORISED = "Uncategorised"
    ],
    PaymentModeMap = [
        UPI = "UPI",
        #"DEBIT CARD" = "Debit Card",
        #"DEBIT-CARD" = "Debit Card",
        DEBIT_CARD = "Debit Card",
        #"CREDIT CARD" = "Credit Card",
        #"CREDIT-CARD" = "Credit Card",
        CREDIT_CARD = "Credit Card",
        CASH = "Cash"
    ],
    CategoryRules = {
        {"Groceries", {"INSTAMART", "DMART", "BIGBASKET", "ZEPTO", "RELIANCE SMART", "BLINKIT"}},
        {"Rent & Utilities", {"HOSTEL", "RENT", "AIRTEL", "BESCOM", "ELECTRICITY", "WIFI", "FIBER"}},
        {"Food & Dining", {"SWIGGY", "ZOMATO", "CANTEEN", "MESS", "CAFE", "FOOD COURT", "CHAI POINT", "DOMINOS"}},
        {"Transport", {"METRO", "UBER", "RAPIDO", "OLA", "IRCTC"}},
        {"Shopping & Personal", {"AMAZON", "MYNTRA", "ZARA", "DECATHLON", "FLIPKART", "NYKAA", "BOOKMYSHOW"}},
        {"Subscriptions & Education", {"SPOTIFY", "COURSERA", "NOTION", "UDEMY", "YOUTUBE", "GOOGLE ONE", "ORACLE", "GITHUB"}}
    },
    CategoryFor = (rawCategory as text, merchant as text) as text =>
        let
            Canonical = Record.FieldOrDefault(
                CategoryMap, Text.Upper(Text.Trim(rawCategory)), null
            ),
            MatchingRules = List.Select(
                CategoryRules,
                (rule) => List.AnyTrue(
                    List.Transform(rule{1}, (keyword) => Text.Contains(merchant, keyword))
                )
            ),
            MatchedCategory = List.First(
                List.Transform(MatchingRules, (rule) => rule{0}),
                "Uncategorised"
            )
        in
            if Canonical <> null then Canonical else MatchedCategory,

    Normalized = Table.TransformColumns(
        UniqueRows,
        {
            {"merchant_description", each Text.Upper(NormalizeSpace(_)), type text},
            {"txn_type", each Text.Upper(NormalizeSpace(_)), type text},
            {"raw_category", each NormalizeSpace(_), type text},
            {"payment_mode", each NormalizeSpace(_), type text}
        }
    ),
    WithReviewFlag = Table.AddColumn(
        Normalized, "needs_review", each [payment_mode] = "", type logical
    ),
    MappedPaymentMode = Table.TransformColumns(
        WithReviewFlag,
        {
            {
                "payment_mode",
                each
                    if _ = "" then "Unknown"
                    else Record.FieldOrDefault(PaymentModeMap, Text.Upper(_), _),
                type text
            }
        }
    ),
    WithParsedDate = Table.AddColumn(
        MappedPaymentMode, "txn_date_parsed", each fxParseDate([txn_date]), type date
    ),
    InvalidDates = Table.SelectRows(WithParsedDate, each [txn_date_parsed] = null),
    ValidDates = Table.SelectRows(WithParsedDate, each [txn_date_parsed] <> null),
    WithParsedAmount = Table.AddColumn(
        ValidDates,
        "amount_parsed",
        each try Number.FromText(Text.Trim(Text.From([amount_inr])), "en-US") otherwise null,
        type number
    ),
    InvalidAmounts = Table.SelectRows(
        WithParsedAmount, each [amount_parsed] = null or [amount_parsed] = 0
    ),
    ValidAmounts = Table.SelectRows(
        WithParsedAmount, each [amount_parsed] <> null and [amount_parsed] <> 0
    ),
    WithSignedAmount = Table.AddColumn(
        ValidAmounts,
        "amount_clean",
        each
            if [txn_type] = "EXPENSE" then Number.Abs([amount_parsed])
            else if [txn_type] = "REFUND" then -Number.Abs([amount_parsed])
            else [amount_parsed],
        type number
    ),
    WithCategory = Table.AddColumn(
        WithSignedAmount,
        "category_name",
        each CategoryFor([raw_category], [merchant_description]),
        type text
    ),
    WithUncategorisedFlag = Table.AddColumn(
        WithCategory, "is_uncategorised", each [category_name] = "Uncategorised", type logical
    ),
    WithMonth = Table.AddColumn(
        WithUncategorisedFlag,
        "txn_month",
        each Date.ToText([txn_date_parsed], [Format = "yyyy-MM", Culture = "en-US"]),
        type text
    ),
    WithMonthEnd = Table.AddColumn(
        WithMonth,
        "is_month_end_boundary",
        each [txn_date_parsed] = Date.EndOfMonth([txn_date_parsed]),
        type logical
    ),
    SelectedCleanColumns = Table.SelectColumns(
        WithMonthEnd,
        {
            "txn_id", "txn_date_parsed", "txn_month", "merchant_description",
            "payment_mode", "txn_type", "amount_clean", "category_name",
            "is_uncategorised", "is_month_end_boundary", "needs_review", "notes"
        }
    ),
    RenamedCleanColumns = Table.RenameColumns(
        SelectedCleanColumns,
        {{"txn_date_parsed", "txn_date"}, {"amount_clean", "amount_inr"}}
    ),
    TypedCleanColumns = Table.TransformColumnTypes(
        RenamedCleanColumns,
        {{"txn_date", type date}, {"amount_inr", Currency.Type}}
    ),
    Clean = Table.Sort(TypedCleanColumns, {{"txn_date", Order.Ascending}, {"txn_id", Order.Ascending}}),

    AddQuarantineReason = (rows as table, reason as text) as table =>
        let
            WithReason = Table.AddColumn(rows, "quarantine_reason", each reason, type text)
        in
            Table.SelectColumns(WithReason, RawColumns & {"quarantine_reason"}),
    Quarantined = Table.Combine(
        {
            AddQuarantineReason(DuplicateRows, "DUPLICATE_TXN_ID"),
            AddQuarantineReason(InvalidDates, "INVALID_OR_MISSING_DATE"),
            AddQuarantineReason(InvalidAmounts, "INVALID_MISSING_OR_ZERO_AMOUNT")
        }
    )
in
    [Clean = Clean, Quarantined = Quarantined]
```

### Query: `Clean_Expenses`

```powerquery
let
    Source = Expense_Audit[Clean]
in
    Source
```

### Query: `Quarantined_QA`

```powerquery
let
    Source = Expense_Audit[Quarantined]
in
    Source
```

### Query: `Monthly_Budgets`

```powerquery
let
    Source = Csv.Document(
        File.Contents(pProjectFolder & "\data\raw\monthly_budgets.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"budget_id", type text},
            {"budget_month", type text},
            {"category_name", type text},
            {"monthly_budget_inr", Currency.Type},
            {"warning_threshold_pct", type number},
            {"breach_threshold_pct", type number}
        },
        "en-US"
    )
in
    Typed
```

### Query: `Categories`

```powerquery
let
    Source = Csv.Document(
        File.Contents(pProjectFolder & "\data\raw\categories.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        PromotedHeaders,
        {{"category_id", Int64.Type}, {"category_name", type text}, {"is_essential", type text}},
        "en-US"
    )
in
    Typed
```

Choose **Home → Close & Load To…**. Load `Clean_Expenses` and `Monthly_Budgets` to their same-named sheets as tables. Load `Quarantined_QA` to its same-named sheet as a table. Load `Raw_Expenses` to a `Raw_Expenses` sheet as a table for row-count reconciliation. Categories can be connection-only or loaded to a `Categories` reference sheet.

Expected output: **204 raw rows = 193 clean rows + 11 quarantined rows**. If Power Query returns different counts, inspect the path, locale, and query errors before building pivots.

## 2. Workbook sheet layout

### `Pivots`

Create a dedicated `Pivots` sheet and place the following PivotTables starting at `A3`, `G3`, `A22`, and `G22`. Use `Clean_Expenses` as the source table and set the Values field caption to `Net Spend (INR)`.

1. **Category share:** Rows = `category_name`; Values = Sum of `amount_inr`; show a second copy as **% of Grand Total**.
2. **Monthly trend and refund reconciliation:** Rows = `txn_month`; Columns = `txn_type`; Values = Sum of `amount_inr`. Add a separate count of `txn_id` if desired.
3. **Category-month budget matrix:** Rows = `category_name`; Columns = `txn_month`; Values = Sum of `amount_inr`. Use the budget-status formula on `Reconciliation` for explicit cap comparisons.
4. **Payment and edge-case audit:** Rows = `payment_mode` (one pivot) or `is_month_end_boundary` (a second pivot); Values = Count of `txn_id` and Sum of `amount_inr`. Add `is_uncategorised` as a filter/row field to review unclassified transactions.

### `Dashboard`

Arrange four KPI cells/cards across the top: net spend **₹1,44,176.00**, total budget **₹1,29,000.00**, budget utilization **111.76%**, and alerts (**17 breaches / 6 warnings**). Place PivotCharts below: monthly net spend by month, category share (bar or donut), and budget cap versus category spend. Add slicers for `txn_month`, `category_name`, `payment_mode`, and `txn_type`. For each slicer choose **Report Connections** and connect all four PivotTables so charts respond together.

### `Reconciliation`

Keep the raw, clean, quarantine row counts and check formulas at the top. Add a monthly table with `txn_month`, net spend, monthly budget cap, and status; include six rows for Jan–Jun 2026. Use the formulas below and format INR values with two decimals.

## 3. Reconciliation formulas

Use the Excel table names `Raw_Expenses`, `Clean_Expenses`, `Quarantined_QA`, and `Monthly_Budgets`.

**Row conservation (expected 0):**

```excel
=ROWS(Raw_Expenses[txn_id])-ROWS(Clean_Expenses[txn_id])-ROWS(Quarantined_QA[txn_id])
```

**Monthly net spend** (month key in `A2`, e.g. `2026-01`):

```excel
=SUMIFS(Clean_Expenses[amount_inr],Clean_Expenses[txn_month],A2)
```

**Monthly budget cap** (month key in `A2`):

```excel
=SUMIFS(Monthly_Budgets[monthly_budget_inr],Monthly_Budgets[budget_month],A2)
```

**Gross outflow + signed refunds = net (expected ₹0.00):**

```excel
=SUMIFS(Clean_Expenses[amount_inr],Clean_Expenses[txn_type],"EXPENSE")+SUMIFS(Clean_Expenses[amount_inr],Clean_Expenses[txn_type],"REFUND")-SUM(Clean_Expenses[amount_inr])
```

**Pivot vs. clean-table total (expected ₹0.00)** — keep the category-share PivotTable anchored at `Pivots!$A$3` and name its Values field `Net Spend (INR)`:

```excel
=GETPIVOTDATA("Net Spend (INR)",Pivots!$A$3)-SUM(Clean_Expenses[amount_inr])
```

For the category-month reconciliation table use category in `B2`, month in `A2`, clean net spend in `C2`, cap in `D2`, and status in `E2`:

```excel
=SUMIFS(Clean_Expenses[amount_inr],Clean_Expenses[txn_month],$A2,Clean_Expenses[category_name],$B2)
```

```excel
=SUMIFS(Monthly_Budgets[monthly_budget_inr],Monthly_Budgets[budget_month],$A2,Monthly_Budgets[category_name],$B2)
```

```excel
=IF(D2=0,"UNBUDGETED",IF(C2/D2>1,"BREACH",IF(C2/D2>=0.8,"WARNING","SAFE")))
```

The pipeline's verified reference totals are **₹1,44,176.00 net spend**, **₹1,48,245.00 gross outflow**, **₹4,069.00 refunds**, and **₹1,29,000.00 budget**. The report-level alert count is **17 breaches** and **6 warnings**.

## 4. Save the workbook

Save the finished workbook in the project root as **`Personal_Expense_Tracker.xlsx`**. Keep the query source path in `pProjectFolder` current if the project directory is moved, then use **Data → Refresh All** and confirm the row-conservation and total checks return zero.
