#!/usr/bin/env python3
"""
NovaCart E-Commerce Analytics — Data quality audit

Python export of notebooks/01_data_quality.ipynb.
Run from the repository root:
    python scripts/01_data_quality.py

The original Jupyter notebook is retained in notebooks/.
"""

# %% [markdown]
# Runtime helper: show tables in Jupyter and print them in a normal Python terminal.
try:
    from IPython import get_ipython
    from IPython.display import display as _ipython_display
except ImportError:
    get_ipython = None
    _ipython_display = None


def display(value):
    """Display a result interactively or print it in a standard terminal."""
    if _ipython_display is not None and get_ipython is not None and get_ipython() is not None:
        _ipython_display(value)
    elif hasattr(value, "to_string"):
        print(value.to_string())
    else:
        print(value)



# %% [markdown]
# # NovaCart E-commerce Analytics
# ## Notebook 01 — Data Quality Audit
#
# **Goal:** Inspect all raw client-style datasets before cleaning or transformation.
#
# We will check:
#
# - File structure and row counts
# - Column names and data types
# - Missing values
# - Duplicate records
# - Invalid dates
# - Invalid numeric values
# - Inconsistent text categories
# - Primary-key uniqueness
# - Foreign-key integrity
# - Cross-table business-rule violations
#
# > Important: This notebook performs **audit only**.  
# > Do not overwrite any files in `data/raw/`.

# %% [markdown]
# ## 1. Import libraries

# %%
from pathlib import Path
import pandas as pd
import numpy as np

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)
display(pd.set_option("display.float_format", lambda x: f"{x:,.2f}"))

# %% [markdown]
# ## 2. Define project paths
#
# This notebook assumes the following project structure:
#
# ```text
# Ecommerce_Analytics_Project/
# │
# ├── data/
# │   ├── raw/
# │   └── cleaned/
# │
# └── notebooks/
#     └── 01_data_quality.ipynb
# ```

# %%
PROJECT_ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "cleaned"

print("Raw data folder:", RAW_DIR.resolve())
print("Clean data folder:", CLEAN_DIR.resolve())

# %% [markdown]
# ## 3. Load all raw datasets

# %%
customers = pd.read_csv(RAW_DIR / "customers.csv")
products = pd.read_csv(RAW_DIR / "products.csv")
orders = pd.read_csv(RAW_DIR / "orders.csv")
order_items = pd.read_csv(RAW_DIR / "order_items.csv")
returns = pd.read_csv(RAW_DIR / "returns.csv")
marketing = pd.read_csv(RAW_DIR / "marketing.csv")

datasets = {
    "customers": customers,
    "products": products,
    "orders": orders,
    "order_items": order_items,
    "returns": returns,
    "marketing": marketing
}

print("Files loaded successfully.")

# %% [markdown]
# ## 4. Dataset overview
#
# First inspect the number of rows and columns in each file.

# %%
overview = []

for name, df in datasets.items():
    overview.append({
        "Dataset": name,
        "Rows": df.shape[0],
        "Columns": df.shape[1]
    })

overview_df = pd.DataFrame(overview)
display(overview_df)

# %% [markdown]
# ## 5. Preview each dataset

# %%
for name, df in datasets.items():
    print("\n" + "=" * 80)
    print(name.upper())
    print("=" * 80)
    display(df.head())

# %% [markdown]
# ## 6. Column names and data types
#
# This helps identify whether numeric/date fields were imported incorrectly.

# %%
for name, df in datasets.items():
    print("\n" + "=" * 80)
    print(name.upper())
    print("=" * 80)
    print(df.dtypes)

# %% [markdown]
# ## 7. Missing-value audit

# %%
missing_report = []

for name, df in datasets.items():
    for col in df.columns:
        missing_count = df[col].isna().sum()
        missing_pct = (missing_count / len(df)) * 100

        if missing_count > 0:
            missing_report.append({
                "Dataset": name,
                "Column": col,
                "Missing_Count": missing_count,
                "Missing_%": round(missing_pct, 2)
            })

missing_df = pd.DataFrame(missing_report)

if len(missing_df):
    display(missing_df.sort_values(["Dataset", "Missing_Count"], ascending=[True, False]))
else:
    print("No missing values found.")

# %% [markdown]
# ## 8. Duplicate-row audit
#
# We check exact duplicate records in each dataset.

# %%
duplicate_report = []

for name, df in datasets.items():
    duplicate_report.append({
        "Dataset": name,
        "Exact_Duplicate_Rows": int(df.duplicated().sum())
    })

duplicate_df = pd.DataFrame(duplicate_report)
display(duplicate_df)

# %% [markdown]
# ## 9. Primary-key uniqueness
#
# Expected unique keys:
#
# - `customers.Customer_ID`
# - `products.Product_ID`
# - `orders.Order_ID`
# - `order_items.Order_Item_ID`
# - `returns.Return_ID`
# - `marketing.Campaign_ID`

# %%
primary_keys = {
    "customers": "Customer_ID",
    "products": "Product_ID",
    "orders": "Order_ID",
    "order_items": "Order_Item_ID",
    "returns": "Return_ID",
    "marketing": "Campaign_ID"
}

pk_report = []

for name, key in primary_keys.items():
    df = datasets[name]

    pk_report.append({
        "Dataset": name,
        "Primary_Key": key,
        "Rows": len(df),
        "Unique_Keys": df[key].nunique(dropna=True),
        "Missing_Keys": int(df[key].isna().sum()),
        "Duplicate_Keys": int(df[key].duplicated().sum())
    })

display(pd.DataFrame(pk_report))

# %% [markdown]
# ## 10. Invalid date audit
#
# We use `errors="coerce"` so invalid strings become `NaT`.
#
# Do not clean them yet — this section is only identifying problems.

# %%
date_columns = {
    "customers": ["Signup_Date"],
    "orders": ["Order_Date", "Ship_Date"],
    "returns": ["Return_Date"],
    "marketing": ["Month"]
}

invalid_dates = []

for name, cols in date_columns.items():
    df = datasets[name]

    for col in cols:
        converted = pd.to_datetime(df[col], errors="coerce")

        # Existing missing values should not be counted as invalid strings.
        invalid_mask = converted.isna() & df[col].notna()

        invalid_dates.append({
            "Dataset": name,
            "Column": col,
            "Invalid_Date_Values": int(invalid_mask.sum())
        })

invalid_dates_df = pd.DataFrame(invalid_dates)
display(invalid_dates_df)

# %% [markdown]
# ### View the actual invalid date values

# %%
for name, cols in date_columns.items():
    df = datasets[name]

    for col in cols:
        converted = pd.to_datetime(df[col], errors="coerce")
        invalid_mask = converted.isna() & df[col].notna()

        if invalid_mask.any():
            print(f"\n{name}.{col}")
            print(df.loc[invalid_mask, col].value_counts().head(20))

# %% [markdown]
# ## 11. Numeric-value audit
#
# We will look for impossible values such as:
#
# - quantity <= 0
# - price <= 0
# - negative revenue
# - discount outside 0–100%
# - negative cost
# - negative refund
# - negative marketing spend
# - clicks greater than impressions

# %%
numeric_issues = []

def add_issue(dataset, rule, count):
    numeric_issues.append({
        "Dataset": dataset,
        "Rule": rule,
        "Issue_Count": int(count)
    })

add_issue("order_items", "Quantity <= 0", (order_items["Quantity"] <= 0).sum())
add_issue("order_items", "Unit_Price <= 0", (order_items["Unit_Price"] <= 0).sum())
add_issue("order_items", "Gross_Sales < 0", (order_items["Gross_Sales"] < 0).sum())
add_issue("order_items", "Net_Sales < 0", (order_items["Net_Sales"] < 0).sum())
add_issue("order_items", "Cost_Amount < 0", (order_items["Cost_Amount"] < 0).sum())
add_issue("order_items", "Discount_Pct < 0 or > 1",
          ((order_items["Discount_Pct"] < 0) | (order_items["Discount_Pct"] > 1)).sum())

add_issue("products", "List_Price <= 0", (products["List_Price"] <= 0).sum())
add_issue("products", "Unit_Cost <= 0", (products["Unit_Cost"] <= 0).sum())

add_issue("returns", "Refund_Amount < 0", (returns["Refund_Amount"] < 0).sum())

add_issue("marketing", "Spend < 0", (marketing["Spend"] < 0).sum())
add_issue("marketing", "Clicks < 0", (marketing["Clicks"] < 0).sum())
add_issue("marketing", "Impressions < 0", (marketing["Impressions"] < 0).sum())
add_issue("marketing", "Clicks > Impressions",
          (marketing["Clicks"] > marketing["Impressions"]).sum())
add_issue("marketing", "Attributed_Orders > Clicks",
          (marketing["Attributed_Orders"] > marketing["Clicks"]).sum())

numeric_issues_df = pd.DataFrame(numeric_issues)
display(numeric_issues_df)

# %% [markdown]
# ## 12. Text/category consistency
#
# This is one of the most important checks for Power BI because inconsistent labels create duplicate categories in visuals.
#
# We'll inspect common business dimensions.

# %%
categorical_columns = {
    "customers": ["City", "State", "Customer_Segment", "Email_Opt_In"],
    "products": ["Category", "Subcategory", "Brand"],
    "orders": ["Channel", "Payment_Method", "Shipping_Method", "Order_Status"],
    "returns": ["Return_Reason", "Return_Status"],
    "marketing": ["Channel", "Campaign_Type"]
}

for name, cols in categorical_columns.items():
    df = datasets[name]

    print("\n" + "=" * 80)
    print(name.upper())
    print("=" * 80)

    for col in cols:
        print(f"\n--- {col} ---")
        print(df[col].value_counts(dropna=False).head(30))

# %% [markdown]
# ## 13. Leading/trailing whitespace audit

# %%
whitespace_report = []

for name, df in datasets.items():
    for col in df.select_dtypes(include="object").columns:
        s = df[col].dropna().astype(str)
        whitespace_count = (s != s.str.strip()).sum()

        if whitespace_count > 0:
            whitespace_report.append({
                "Dataset": name,
                "Column": col,
                "Whitespace_Issues": int(whitespace_count)
            })

whitespace_df = pd.DataFrame(whitespace_report)
display(whitespace_df)

# %% [markdown]
# ## 14. Foreign-key integrity
#
# Relationships expected:
#
# - `orders.Customer_ID` → `customers.Customer_ID`
# - `order_items.Order_ID` → `orders.Order_ID`
# - `order_items.Product_ID` → `products.Product_ID`
# - `returns.Order_Item_ID` → `order_items.Order_Item_ID`
# - `returns.Order_ID` → `orders.Order_ID`
# - `returns.Product_ID` → `products.Product_ID`

# %%
fk_report = []

def check_fk(child_name, child_df, child_col, parent_name, parent_df, parent_col):
    missing_refs = (
        child_df[child_col]
        .dropna()
        .isin(parent_df[parent_col])
        .eq(False)
        .sum()
    )

    fk_report.append({
        "Child_Table": child_name,
        "Child_Key": child_col,
        "Parent_Table": parent_name,
        "Parent_Key": parent_col,
        "Missing_References": int(missing_refs)
    })

check_fk("orders", orders, "Customer_ID",
         "customers", customers, "Customer_ID")

check_fk("order_items", order_items, "Order_ID",
         "orders", orders, "Order_ID")

check_fk("order_items", order_items, "Product_ID",
         "products", products, "Product_ID")

check_fk("returns", returns, "Order_Item_ID",
         "order_items", order_items, "Order_Item_ID")

check_fk("returns", returns, "Order_ID",
         "orders", orders, "Order_ID")

check_fk("returns", returns, "Product_ID",
         "products", products, "Product_ID")

fk_df = pd.DataFrame(fk_report)
display(fk_df)

# %% [markdown]
# ## 15. Cross-table business-rule checks
#
# These checks go beyond simple nulls and duplicates.

# %%
business_rule_issues = []

def add_business_issue(rule, count):
    business_rule_issues.append({
        "Rule": rule,
        "Issue_Count": int(count)
    })

# Prepare valid dates safely.
orders_check = orders.copy()
orders_check["Order_Date_Parsed"] = pd.to_datetime(
    orders_check["Order_Date"], errors="coerce"
)
orders_check["Ship_Date_Parsed"] = pd.to_datetime(
    orders_check["Ship_Date"], errors="coerce"
)

# Ship date before order date
mask = (
    orders_check["Ship_Date_Parsed"].notna()
    & orders_check["Order_Date_Parsed"].notna()
    & (orders_check["Ship_Date_Parsed"] < orders_check["Order_Date_Parsed"])
)
add_business_issue("Ship_Date earlier than Order_Date", mask.sum())

# Completed order missing ship date
mask = (
    orders["Order_Status"].eq("Completed")
    & orders_check["Ship_Date_Parsed"].isna()
)
add_business_issue("Completed order missing/invalid Ship_Date", mask.sum())

# Cancelled order with recognized sales
cancelled_ids = set(
    orders.loc[orders["Order_Status"].eq("Cancelled"), "Order_ID"]
)

mask = (
    order_items["Order_ID"].isin(cancelled_ids)
    & (order_items["Net_Sales"] != 0)
)
add_business_issue("Cancelled order item with non-zero Net_Sales", mask.sum())

# Profit mathematical check
expected_profit = (
    order_items["Net_Sales"] - order_items["Cost_Amount"]
)

mask = ~np.isclose(
    order_items["Profit"].fillna(np.nan),
    expected_profit.fillna(np.nan),
    atol=0.02,
    equal_nan=True
)

add_business_issue("Profit != Net_Sales - Cost_Amount", mask.sum())

# Gross sales mathematical check
expected_gross = (
    order_items["Quantity"] * order_items["Unit_Price"]
)

mask = ~np.isclose(
    order_items["Gross_Sales"].fillna(np.nan),
    expected_gross.fillna(np.nan),
    atol=0.02,
    equal_nan=True
)

add_business_issue("Gross_Sales != Quantity × Unit_Price", mask.sum())

business_rules_df = pd.DataFrame(business_rule_issues)
display(business_rules_df)

# %% [markdown]
# ## 16. Inspect suspected duplicate order items
#
# The raw dataset intentionally contains some duplicate transaction lines.

# %%
duplicate_items = order_items[
    order_items.duplicated(keep=False)
].sort_values("Order_ID")

print("Duplicate order-item rows:", len(duplicate_items))
display(duplicate_items.head(20))

# %% [markdown]
# ## 17. Quick statistical summary

# %%
print("ORDER ITEMS")
display(
    order_items[
        [
            "Quantity",
            "Unit_Price",
            "Discount_Pct",
            "Gross_Sales",
            "Net_Sales",
            "Cost_Amount",
            "Profit"
        ]
    ].describe()
)

print("\nPRODUCTS")
display(
    products[
        [
            "List_Price",
            "Unit_Cost",
            "Base_Margin",
            "Base_Return_Rate"
        ]
    ].describe()
)

print("\nMARKETING")
display(
    marketing[
        [
            "Spend",
            "Impressions",
            "Clicks",
            "Attributed_Orders",
            "CTR",
            "Conversion_Rate"
        ]
    ].describe()
)

# %% [markdown]
# ## 18. Build final data-quality summary

# %%
summary_rows = []

summary_rows.append({
    "Check": "Missing values",
    "Issues_Found": int(missing_df["Missing_Count"].sum()) if len(missing_df) else 0
})

summary_rows.append({
    "Check": "Exact duplicate rows",
    "Issues_Found": int(duplicate_df["Exact_Duplicate_Rows"].sum())
})

summary_rows.append({
    "Check": "Duplicate primary keys",
    "Issues_Found": int(pd.DataFrame(pk_report)["Duplicate_Keys"].sum())
})

summary_rows.append({
    "Check": "Invalid date values",
    "Issues_Found": int(invalid_dates_df["Invalid_Date_Values"].sum())
})

summary_rows.append({
    "Check": "Numeric-rule violations",
    "Issues_Found": int(numeric_issues_df["Issue_Count"].sum())
})

summary_rows.append({
    "Check": "Whitespace issues",
    "Issues_Found": int(whitespace_df["Whitespace_Issues"].sum()) if len(whitespace_df) else 0
})

summary_rows.append({
    "Check": "Foreign-key violations",
    "Issues_Found": int(fk_df["Missing_References"].sum())
})

summary_rows.append({
    "Check": "Business-rule violations",
    "Issues_Found": int(business_rules_df["Issue_Count"].sum())
})

quality_summary = pd.DataFrame(summary_rows)
display(quality_summary)

# %% [markdown]
# ## 19. Audit conclusion
#
# At this stage, **do not fix anything yet**.
#
# The purpose of this notebook is to create a documented baseline of the problems found in the raw client data.
#
# Typical issues expected in this project include:
#
# - missing values
# - duplicate transaction rows
# - invalid dates
# - inconsistent capitalization
# - leading/trailing spaces
# - city misspellings
# - negative quantities
# - zero unit prices
# - missing product IDs
# - inconsistent payment/channel labels
# - inconsistent return reasons/status
# - missing marketing metrics
#
