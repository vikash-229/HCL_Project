# ER & Star-Schema Diagram (`Oracle SQL`)

## Star-Schema Architecture
The Oracle data model follows a clean star-schema design centered on `FACT_EXPENSES`, linked to `DIM_CATEGORY` and `DIM_PAYMENT_MODE`, alongside `MONTHLY_BUDGETS` for target caps and `BUDGET_ALERT_LOG` populated by the PL/SQL budget check procedure.

```mermaid
erDiagram
    DIM_CATEGORY ||--o{ FACT_EXPENSES : "classifies"
    DIM_PAYMENT_MODE ||--o{ FACT_EXPENSES : "paid_via"
    DIM_CATEGORY ||--o{ MONTHLY_BUDGETS : "capped_by"

    DIM_CATEGORY {
        NUMBER category_id PK
        VARCHAR2 category_name UK
        CHAR is_essential
        TIMESTAMP created_at
    }

    DIM_PAYMENT_MODE {
        NUMBER payment_mode_id PK
        VARCHAR2 mode_name UK
    }

    MONTHLY_BUDGETS {
        NUMBER budget_id PK
        VARCHAR2 budget_month
        NUMBER category_id FK
        NUMBER monthly_budget_inr
        NUMBER warning_threshold_pct
        NUMBER breach_threshold_pct
    }

    FACT_EXPENSES {
        VARCHAR2 txn_id PK
        DATE txn_date
        VARCHAR2 txn_month "VIRTUAL YYYY-MM"
        VARCHAR2 merchant_description
        NUMBER category_id FK
        NUMBER payment_mode_id FK
        VARCHAR2 txn_type "EXPENSE or REFUND"
        NUMBER amount_inr
        CHAR is_uncategorised "Y or N"
        CHAR is_month_end_boundary "Y or N"
        VARCHAR2 notes
    }

    BUDGET_ALERT_LOG {
        NUMBER alert_id PK
        VARCHAR2 budget_month
        VARCHAR2 category_name
        NUMBER net_spend_inr
        NUMBER budget_cap_inr
        NUMBER utilization_pct
        NUMBER variance_inr
        VARCHAR2 alert_status "SAFE, WARNING, BREACH"
        TIMESTAMP checked_at
    }
```

## Design Highlights
- **Virtual Column `txn_month`:** Generated automatically as `TO_CHAR(txn_date, 'YYYY-MM')` in Oracle SQL, ensuring month-end boundary dates (`Jan 31`, `Feb 28`, `Mar 31`, etc.) always group into their exact calendar month.
- **Composite Unique Constraint:** `MONTHLY_BUDGETS` enforces `(budget_month, category_id)` uniqueness so each category has one unambiguous cap per month.
- **Audit Isolation:** `BUDGET_ALERT_LOG` records every PL/SQL threshold evaluation (`SAFE`, `WARNING`, `BREACH`) for historical Power BI reporting.
