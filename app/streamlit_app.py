"""
Streamlit Dashboard: Personal Expense Tracker and Budget Dashboard
Reads cleaned fact and budget CSVs from data/clean/, provides sidebar filters,
displays 4 KPI tiles and 3 interactive charts, and updates dynamically.
"""

from __future__ import annotations

from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_EXPENSES_PATH = BASE_DIR / "data" / "clean" / "clean_expenses.csv"
CLEAN_BUDGETS_PATH = BASE_DIR / "data" / "clean" / "monthly_budgets.csv"

st.set_page_config(
    page_title="Personal Expense Tracker & Budget Dashboard",
    layout="wide",
)


@st.cache_data
def load_cleaned_data(
    expenses_path: str,
    budgets_path: str,
    expenses_mtime_ns: int,
    budgets_mtime_ns: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load cleaned CSVs; file modification times are part of the cache key."""
    expenses = pd.read_csv(expenses_path)
    budgets = pd.read_csv(budgets_path)
    return expenses, budgets


def format_inr(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value):,.0f}"


def evaluate_status(utilization_pct: float, budget_cap: float) -> str:
    if budget_cap <= 0:
        return "Unbudgeted"
    if utilization_pct > 100.0:
        return "BREACH (>100%)"
    if utilization_pct >= 80.0:
        return "WARNING (80-100%)"
    return "SAFE (<80%)"


def main() -> None:
    st.title("Personal Expense Tracker & Budget Dashboard")
    st.caption(
        "Data Source: Cleaned fact table `data/clean/clean_expenses.csv` and budget reference "
        "`data/clean/monthly_budgets.csv` (derived from `data/raw/raw_expenses.csv`, INR)."
    )

    if not CLEAN_EXPENSES_PATH.exists() or not CLEAN_BUDGETS_PATH.exists():
        st.error(
            "Cleaned data files not found in `data/clean/`. "
            "Please run `python python/clean_data_pipeline.py` first."
        )
        st.stop()

    expenses_df, budgets_df = load_cleaned_data(
        str(CLEAN_EXPENSES_PATH),
        str(CLEAN_BUDGETS_PATH),
        CLEAN_EXPENSES_PATH.stat().st_mtime_ns,
        CLEAN_BUDGETS_PATH.stat().st_mtime_ns,
    )

    # -------------------------------------------------------------------------
    # Sidebar Filters
    # -------------------------------------------------------------------------
    st.sidebar.header("Dashboard Filters")

    all_months = sorted(expenses_df["txn_month"].unique().tolist())
    selected_months = st.sidebar.multiselect(
        "Month (YYYY-MM)",
        options=all_months,
        default=all_months,
    )

    all_categories = sorted(expenses_df["category_name"].unique().tolist())
    selected_categories = st.sidebar.multiselect(
        "Category",
        options=all_categories,
        default=all_categories,
    )

    all_modes = sorted(expenses_df["payment_mode"].unique().tolist())
    selected_modes = st.sidebar.multiselect(
        "Payment Mode",
        options=all_modes,
        default=all_modes,
    )

    all_types = sorted(expenses_df["txn_type"].unique().tolist())
    selected_types = st.sidebar.multiselect(
        "Transaction Type",
        options=all_types,
        default=all_types,
    )

    only_month_end = st.sidebar.checkbox("Only Month-End Boundary Dates", value=False)
    only_uncategorised = st.sidebar.checkbox("Only Uncategorised Merchants", value=False)

    # Apply filters to fact table
    filtered_df = expenses_df[
        expenses_df["txn_month"].isin(selected_months)
        & expenses_df["category_name"].isin(selected_categories)
        & expenses_df["payment_mode"].isin(selected_modes)
        & expenses_df["txn_type"].isin(selected_types)
    ].copy()

    if only_month_end:
        filtered_df = filtered_df[
            filtered_df["is_month_end_boundary"].astype(str).str.lower().isin(["true", "1", "y"])
        ]
    if only_uncategorised:
        filtered_df = filtered_df[
            filtered_df["is_uncategorised"].astype(str).str.lower().isin(["true", "1", "y"])
        ]

    # Filter matching budget caps for active months & categories
    filtered_budgets = budgets_df[
        budgets_df["budget_month"].isin(selected_months)
        & budgets_df["category_name"].isin(selected_categories)
    ].copy()

    if filtered_df.empty:
        st.warning("No transactions match the selected sidebar filters. Adjust your filters to view metrics.")
        st.stop()

    # -------------------------------------------------------------------------
    # 4 KPI Tiles
    # -------------------------------------------------------------------------
    net_spend = float(filtered_df["amount_inr"].sum())
    total_refunds = float(filtered_df.loc[filtered_df["txn_type"] == "REFUND", "amount_inr"].abs().sum())
    total_budget_cap = float(filtered_budgets["monthly_budget_inr"].sum())
    utilization_pct = (net_spend / total_budget_cap * 100.0) if total_budget_cap > 0 else 0.0
    overall_status = evaluate_status(utilization_pct, total_budget_cap)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Net Spend (INR)", format_inr(net_spend), f"{len(filtered_df)} transactions")
    k2.metric("Allocated Budget Cap", format_inr(total_budget_cap), f"{len(selected_months)} month(s)")
    k3.metric("Budget Utilization", f"{utilization_pct:.1f}%", overall_status)
    k4.metric("Total Refunds", format_inr(total_refunds), "Deducted from gross")

    st.divider()

    # -------------------------------------------------------------------------
    # 3 Charts (Updated Dynamically with Filters)
    # -------------------------------------------------------------------------
    col_left, col_right = st.columns(2)

    # Chart 1: Monthly Net Spend Trend
    with col_left:
        st.subheader("1. Monthly Net Spend Trend")
        monthly_df = (
            filtered_df.groupby("txn_month", as_index=False)["amount_inr"]
            .sum()
            .rename(columns={"amount_inr": "net_spend_inr"})
            .sort_values("txn_month")
        )
        trend_chart = (
            alt.Chart(monthly_df)
            .mark_line(point=True, strokeWidth=2.5, color="#1D4ED8")
            .encode(
                x=alt.X("txn_month:N", title="Month (YYYY-MM)"),
                y=alt.Y("net_spend_inr:Q", title="Net Spend (INR)"),
                tooltip=["txn_month", alt.Tooltip("net_spend_inr:Q", format=",.2f", title="Net Spend (INR)")],
            )
            .properties(height=320)
        )
        st.altair_chart(trend_chart, use_container_width=True)

    # Chart 2: Net Spend by Category
    with col_right:
        st.subheader("2. Net Spend by Category")
        cat_df = (
            filtered_df.groupby("category_name", as_index=False)["amount_inr"]
            .sum()
            .rename(columns={"amount_inr": "net_spend_inr"})
            .sort_values("net_spend_inr", ascending=False)
        )
        cat_chart = (
            alt.Chart(cat_df)
            .mark_bar(color="#0F766E")
            .encode(
                x=alt.X("net_spend_inr:Q", title="Net Spend (INR)"),
                y=alt.Y("category_name:N", sort="-x", title="Category"),
                tooltip=["category_name", alt.Tooltip("net_spend_inr:Q", format=",.2f", title="Net Spend (INR)")],
            )
            .properties(height=320)
        )
        st.altair_chart(cat_chart, use_container_width=True)

    # Chart 3: Budget vs. Actual Spend by Category
    st.subheader("3. Budget Cap vs. Actual Net Spend by Category")
    budget_cat = (
        filtered_budgets.groupby("category_name", as_index=False)["monthly_budget_inr"]
        .sum()
        .rename(columns={"monthly_budget_inr": "Budget Cap (INR)"})
    )
    actual_cat = (
        filtered_df.groupby("category_name", as_index=False)["amount_inr"]
        .sum()
        .rename(columns={"amount_inr": "Actual Net Spend (INR)"})
    )
    bva_df = actual_cat.merge(budget_cat, on="category_name", how="outer").fillna(0.0)
    bva_long = bva_df.melt(
        id_vars=["category_name"],
        value_vars=["Budget Cap (INR)", "Actual Net Spend (INR)"],
        var_name="Metric",
        value_name="Amount_INR",
    )
    bva_chart = (
        alt.Chart(bva_long)
        .mark_bar()
        .encode(
            x=alt.X("category_name:N", title="Category"),
            y=alt.Y("Amount_INR:Q", title="Amount (INR)"),
            xOffset="Metric:N",
            color=alt.Color(
                "Metric:N",
                scale=alt.Scale(
                    domain=["Budget Cap (INR)", "Actual Net Spend (INR)"],
                    range=["#94A3B8", "#1D4ED8"],
                ),
            ),
            tooltip=["category_name", "Metric", alt.Tooltip("Amount_INR:Q", format=",.2f", title="INR")],
        )
        .properties(height=340)
    )
    st.altair_chart(bva_chart, use_container_width=True)

    # Filtered Ledger Preview
    with st.expander("View Filtered Transactions"):
        st.dataframe(
            filtered_df[
                [
                    "txn_id",
                    "txn_date",
                    "merchant_description",
                    "category_name",
                    "payment_mode",
                    "txn_type",
                    "amount_inr",
                    "is_month_end_boundary",
                ]
            ].sort_values("txn_date", ascending=False),
            use_container_width=True,
            hide_index=True,
        )


if __name__ == "__main__":
    main()
