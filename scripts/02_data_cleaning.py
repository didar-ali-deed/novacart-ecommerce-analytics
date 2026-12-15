#!/usr/bin/env python3
"""
NovaCart E-Commerce Analytics — Data cleaning and validation

Python export of notebooks/02_data_cleaning.ipynb.
Run from the repository root:
    python scripts/02_data_cleaning.py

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
# ## Notebook 02 — Data Cleaning
#
# This notebook continues directly from `01_data_quality.ipynb`.
#
# ### Objectives
#
# We will clean and standardize:
#
# - Missing values
# - Duplicate transaction rows
# - Invalid dates
# - Inconsistent capitalization
# - Leading/trailing whitespace
# - City misspellings
# - Payment/channel naming inconsistencies
# - Negative quantities
# - Zero prices
# - Missing product IDs
# - Return-data inconsistencies
# - Marketing missing values
#
# We will also:
#
# - Preserve all files in `data/raw/`
# - Save cleaned files into `data/cleaned/`
# - Recalculate financial columns where necessary
# - Validate primary keys and foreign keys after cleaning
# - Produce a final cleaning summary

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

# %%
PROJECT_ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "cleaned"

CLEAN_DIR.mkdir(parents=True, exist_ok=True)

print("Raw:", RAW_DIR.resolve())
print("Cleaned:", CLEAN_DIR.resolve())

# %% [markdown]
# ## 3. Load raw datasets
#
# We always load fresh copies from the raw folder so the source data remains unchanged.

# %%
customers = pd.read_csv(RAW_DIR / "customers.csv")
products = pd.read_csv(RAW_DIR / "products.csv")
orders = pd.read_csv(RAW_DIR / "orders.csv")
order_items = pd.read_csv(RAW_DIR / "order_items.csv")
returns = pd.read_csv(RAW_DIR / "returns.csv")
marketing = pd.read_csv(RAW_DIR / "marketing.csv")

print("Raw datasets loaded.")

# %% [markdown]
# ## 4. Record starting row counts
#
# This lets us explain exactly what changed during cleaning.

# %%
starting_rows = {
    "customers": len(customers),
    "products": len(products),
    "orders": len(orders),
    "order_items": len(order_items),
    "returns": len(returns),
    "marketing": len(marketing)
}

display(
    pd.DataFrame(
        starting_rows.items(),
        columns=["Dataset", "Starting_Rows"]
    )
)

# %% [markdown]
# # Part A — Customers Cleaning

# %% [markdown]
# ## 5. Inspect customer issues

# %%
print("Missing values:")
display(customers.isna().sum())

print("\nTop city values:")
display(customers["City"].value_counts(dropna=False).head(30))

print("\nEmail opt-in values:")
display(customers["Email_Opt_In"].value_counts(dropna=False))

# %% [markdown]
# ## 6. Standardize customer text
#
# We will:
#
# - strip leading/trailing spaces
# - standardize city casing
# - repair known city misspellings
# - standardize segment and email opt-in values

# %%
text_cols = ["Customer_Name", "City", "State", "Customer_Segment", "Email_Opt_In"]

for col in text_cols:
    customers[col] = customers[col].astype("string").str.strip()

customers["City"] = customers["City"].str.title()
customers["Customer_Segment"] = customers["Customer_Segment"].str.title()
customers["Email_Opt_In"] = customers["Email_Opt_In"].str.title()

city_corrections = {
    "New Yrok": "New York",
    "Los Angles": "Los Angeles",
    "Chcago": "Chicago",
    "Huston": "Houston",
    "Seatle": "Seattle"
}

customers["City"] = customers["City"].replace(city_corrections)

display(customers["City"].value_counts().head(25))

# %% [markdown]
# ## 7. Handle missing customer values
#
# For `Email_Opt_In`, missing values are treated as `Unknown` instead of assuming Yes/No.

# %%
customers["Email_Opt_In"] = customers["Email_Opt_In"].fillna("Unknown")

print(customers["Email_Opt_In"].value_counts(dropna=False))

# %% [markdown]
# ## 8. Parse customer signup dates

# %%
customers["Signup_Date"] = pd.to_datetime(
    customers["Signup_Date"],
    errors="coerce"
)

print("Invalid Signup_Date values:", customers["Signup_Date"].isna().sum())

# %% [markdown]
# # Part B — Product Cleaning

# %% [markdown]
# ## 9. Standardize product text

# %%
product_text_cols = ["Product_Name", "Category", "Subcategory", "Brand"]

for col in product_text_cols:
    products[col] = products[col].astype("string").str.strip()

products["Category"] = products["Category"].str.title()
products["Subcategory"] = products["Subcategory"].str.title()

print("Categories:")
display(products["Category"].value_counts())

print("\nMissing brands:")
print(products["Brand"].isna().sum())

# %% [markdown]
# ## 10. Handle missing product brands
#
# A missing brand should not cause rows to be dropped. We label it `Unknown`.

# %%
products["Brand"] = products["Brand"].fillna("Unknown")

print("Missing brands after cleaning:", products["Brand"].isna().sum())

# %% [markdown]
# ## 11. Validate product numeric fields

# %%
product_numeric_cols = [
    "List_Price",
    "Unit_Cost",
    "Base_Margin",
    "Base_Return_Rate"
]

for col in product_numeric_cols:
    products[col] = pd.to_numeric(products[col], errors="coerce")

print(products[product_numeric_cols].describe())

# %% [markdown]
# # Part C — Orders Cleaning

# %% [markdown]
# ## 12. Standardize order categories

# %%
order_text_cols = [
    "Channel",
    "Payment_Method",
    "Shipping_Method",
    "Order_Status"
]

for col in order_text_cols:
    orders[col] = orders[col].astype("string").str.strip()

orders["Channel"] = orders["Channel"].str.title()
orders["Payment_Method"] = orders["Payment_Method"].str.title()
orders["Shipping_Method"] = orders["Shipping_Method"].str.title()
orders["Order_Status"] = orders["Order_Status"].str.title()

print("Channels:")
display(orders["Channel"].value_counts(dropna=False))

print("\nPayment methods:")
display(orders["Payment_Method"].value_counts(dropna=False))

# %% [markdown]
# ## 13. Correct capitalization-sensitive payment labels
#
# `.str.title()` changes some brand names undesirably, so we explicitly restore canonical business labels.

# %%
payment_corrections = {
    "Paypal": "PayPal",
    "Apple Pay": "Apple Pay",
    "Google Pay": "Google Pay",
    "Buy Now Pay Later": "Buy Now Pay Later",
    "Credit Card": "Credit Card",
    "Debit Card": "Debit Card"
}

orders["Payment_Method"] = orders["Payment_Method"].replace(payment_corrections)

channel_corrections = {
    "Paid Search": "Paid Search",
    "Organic Search": "Organic Search",
    "Social Media": "Social Media",
    "Email": "Email",
    "Direct": "Direct",
    "Referral": "Referral",
    "Marketplace": "Marketplace"
}

orders["Channel"] = orders["Channel"].replace(channel_corrections)

# %% [markdown]
# ## 14. Parse order and shipping dates
#
# Invalid text values become `NaT`.

# %%
orders["Order_Date"] = pd.to_datetime(
    orders["Order_Date"],
    errors="coerce"
)

orders["Ship_Date"] = pd.to_datetime(
    orders["Ship_Date"],
    errors="coerce"
)

print("Invalid/missing Order_Date:", orders["Order_Date"].isna().sum())
print("Invalid/missing Ship_Date:", orders["Ship_Date"].isna().sum())

# %% [markdown]
# ## 15. Handle missing shipping methods
#
# For completed orders with missing shipping method, we label the value `Unknown`.
#
# Cancelled orders do not need a shipping method.

# %%
orders.loc[
    orders["Shipping_Method"].isna()
    & orders["Order_Status"].eq("Completed"),
    "Shipping_Method"
] = "Unknown"

orders.loc[
    orders["Shipping_Method"].isna()
    & orders["Order_Status"].eq("Cancelled"),
    "Shipping_Method"
] = "Not Applicable"

print(orders["Shipping_Method"].value_counts(dropna=False))

# %% [markdown]
# ## 16. Remove orders with invalid Order_Date
#
# An order without a valid transaction date cannot be reliably used in time-series analysis.
#
# We remove only rows where the original raw value was invalid.

# %%
invalid_order_date_rows = orders["Order_Date"].isna().sum()

orders = orders.loc[
    orders["Order_Date"].notna()
].copy()

print("Removed invalid Order_Date rows:", invalid_order_date_rows)
print("Remaining orders:", len(orders))

# %% [markdown]
# # Part D — Order Items Cleaning

# %% [markdown]
# ## 17. Remove exact duplicate transaction lines

# %%
duplicates_before = order_items.duplicated().sum()

order_items = order_items.drop_duplicates().copy()

print("Exact duplicate rows removed:", duplicates_before)
print("Rows remaining:", len(order_items))

# %% [markdown]
# ## 18. Convert numeric columns

# %%
item_numeric_cols = [
    "Quantity",
    "Unit_Price",
    "Discount_Pct",
    "Gross_Sales",
    "Discount_Amount",
    "Net_Sales",
    "Cost_Amount",
    "Profit"
]

for col in item_numeric_cols:
    order_items[col] = pd.to_numeric(
        order_items[col],
        errors="coerce"
    )

display(order_items[item_numeric_cols].describe())

# %% [markdown]
# ## 19. Handle missing product IDs
#
# Rows without `Product_ID` cannot be connected to the product dimension.
#
# We remove them because product-level reporting would otherwise be incorrect.

# %%
missing_product_ids = order_items["Product_ID"].isna().sum()

order_items = order_items.loc[
    order_items["Product_ID"].notna()
].copy()

print("Rows removed for missing Product_ID:", missing_product_ids)

# %% [markdown]
# ## 20. Fix invalid quantities and prices
#
# We use the trusted product table to repair these fields.
#
# - Negative/zero quantities are set to 1.
# - Zero/missing unit price is restored from `products.List_Price`.

# %%
invalid_qty = order_items["Quantity"].isna() | (order_items["Quantity"] <= 0)

print("Invalid quantities before:", invalid_qty.sum())

order_items.loc[invalid_qty, "Quantity"] = 1

price_lookup = products.set_index("Product_ID")["List_Price"]

invalid_price = (
    order_items["Unit_Price"].isna()
    | (order_items["Unit_Price"] <= 0)
)

order_items.loc[
    invalid_price,
    "Unit_Price"
] = order_items.loc[
    invalid_price,
    "Product_ID"
].map(price_lookup)

print("Invalid prices repaired:", invalid_price.sum())

# %% [markdown]
# ## 21. Handle missing discounts
#
# If discount is missing, use `0` rather than deleting the sale.

# %%
missing_discount = order_items["Discount_Pct"].isna().sum()

order_items["Discount_Pct"] = (
    order_items["Discount_Pct"]
    .fillna(0)
    .clip(lower=0, upper=1)
)

print("Missing discounts filled:", missing_discount)

# %% [markdown]
# ## 22. Recalculate financial columns
#
# Because quantity, unit price, and discount may have been repaired, we must recalculate the downstream financial fields.
#
# Business formulas:
#
# ```text
# Gross Sales      = Quantity × Unit Price
# Discount Amount  = Gross Sales × Discount %
# Net Sales        = Gross Sales - Discount Amount
# Cost Amount      = Quantity × Product Unit Cost
# Profit           = Net Sales - Cost Amount
# ```
#
# Cancelled orders will have zero recognized revenue, cost, and profit.

# %%
cost_lookup = products.set_index("Product_ID")["Unit_Cost"]

order_items["Gross_Sales"] = (
    order_items["Quantity"] * order_items["Unit_Price"]
)

order_items["Discount_Amount"] = (
    order_items["Gross_Sales"] * order_items["Discount_Pct"]
)

order_items["Net_Sales"] = (
    order_items["Gross_Sales"] - order_items["Discount_Amount"]
)

order_items["Cost_Amount"] = (
    order_items["Quantity"]
    * order_items["Product_ID"].map(cost_lookup)
)

valid_order_status = orders.set_index("Order_ID")["Order_Status"]

order_items["Order_Status"] = (
    order_items["Order_ID"].map(valid_order_status)
)

cancel_mask = order_items["Order_Status"].eq("Cancelled")

order_items.loc[
    cancel_mask,
    ["Discount_Amount", "Net_Sales", "Cost_Amount"]
] = 0

order_items["Profit"] = (
    order_items["Net_Sales"] - order_items["Cost_Amount"]
)

money_cols = [
    "Unit_Price",
    "Gross_Sales",
    "Discount_Amount",
    "Net_Sales",
    "Cost_Amount",
    "Profit"
]

order_items[money_cols] = order_items[money_cols].round(2)

order_items.drop(
    columns=["Order_Status"],
    inplace=True
)

display(order_items.head())

# %% [markdown]
# ## 23. Remove orphan order-item rows
#
# Because invalid orders were removed earlier, any order items linked to those removed orders must also be removed.

# %%
valid_order_ids = set(orders["Order_ID"])

orphan_items = (~order_items["Order_ID"].isin(valid_order_ids)).sum()

order_items = order_items[
    order_items["Order_ID"].isin(valid_order_ids)
].copy()

print("Orphan order-item rows removed:", orphan_items)

# %% [markdown]
# # Part E — Returns Cleaning

# %% [markdown]
# ## 24. Standardize return fields

# %%
returns["Return_Reason"] = (
    returns["Return_Reason"]
    .astype("string")
    .str.strip()
    .str.title()
)

returns["Return_Status"] = (
    returns["Return_Status"]
    .astype("string")
    .str.strip()
    .str.title()
)

returns["Return_Status"] = returns["Return_Status"].fillna("Unknown")

display(returns["Return_Reason"].value_counts(dropna=False))
display(returns["Return_Status"].value_counts(dropna=False))

# %% [markdown]
# ## 25. Parse return dates

# %%
returns["Return_Date"] = pd.to_datetime(
    returns["Return_Date"],
    errors="coerce"
)

invalid_return_dates = returns["Return_Date"].isna().sum()

print("Invalid return dates:", invalid_return_dates)

# %% [markdown]
# ## 26. Repair missing refund amounts
#
# We use the cleaned order-item `Net_Sales` value as a reasonable fallback only where a refund amount is missing.
#
# This preserves the row while keeping the logic auditable.

# %%
net_sales_lookup = order_items.set_index(
    "Order_Item_ID"
)["Net_Sales"]

missing_refunds = returns["Refund_Amount"].isna()

returns.loc[
    missing_refunds,
    "Refund_Amount"
] = returns.loc[
    missing_refunds,
    "Order_Item_ID"
].map(net_sales_lookup)

print("Missing refunds repaired:", missing_refunds.sum())

# %% [markdown]
# ## 27. Remove invalid/orphan return rows
#
# A return should reference an existing cleaned order item.
#
# Rows with invalid return dates are also removed.

# %%
valid_item_ids = set(order_items["Order_Item_ID"])

orphan_return_mask = (
    ~returns["Order_Item_ID"].isin(valid_item_ids)
)

invalid_return_mask = returns["Return_Date"].isna()

print("Orphan return rows:", orphan_return_mask.sum())
print("Invalid-date return rows:", invalid_return_mask.sum())

returns = returns.loc[
    ~orphan_return_mask
    & ~invalid_return_mask
].copy()

# %% [markdown]
# # Part F — Marketing Cleaning

# %% [markdown]
# ## 28. Standardize marketing categories

# %%
marketing["Channel"] = (
    marketing["Channel"]
    .astype("string")
    .str.strip()
    .str.title()
)

marketing["Campaign_Type"] = (
    marketing["Campaign_Type"]
    .astype("string")
    .str.strip()
    .str.title()
)

marketing["Month"] = pd.to_datetime(
    marketing["Month"],
    errors="coerce"
)

display(marketing["Channel"].value_counts())
display(marketing["Campaign_Type"].value_counts())

# %% [markdown]
# ## 29. Repair missing marketing values
#
# For missing `Spend` and `Clicks`, we use the median within the same marketing channel.
#
# This is preferable to using one global median because channels have different economics.

# %%
marketing["Spend"] = pd.to_numeric(
    marketing["Spend"],
    errors="coerce"
)

marketing["Clicks"] = pd.to_numeric(
    marketing["Clicks"],
    errors="coerce"
)

marketing["Spend"] = (
    marketing["Spend"]
    .fillna(
        marketing.groupby("Channel")["Spend"]
        .transform("median")
    )
)

marketing["Clicks"] = (
    marketing["Clicks"]
    .fillna(
        marketing.groupby("Channel")["Clicks"]
        .transform("median")
    )
)

print("Missing spend:", marketing["Spend"].isna().sum())
print("Missing clicks:", marketing["Clicks"].isna().sum())

# %% [markdown]
# ## 30. Recalculate marketing KPIs
#
# Because clicks may have been repaired, CTR is recalculated.
#
# ```text
# CTR = Clicks / Impressions
# Conversion Rate = Attributed Orders / Clicks
# ```

# %%
marketing["CTR"] = (
    marketing["Clicks"]
    / marketing["Impressions"]
)

marketing["Conversion_Rate"] = (
    marketing["Attributed_Orders"]
    / marketing["Clicks"]
)

marketing["CTR"] = marketing["CTR"].round(4)
marketing["Conversion_Rate"] = marketing["Conversion_Rate"].round(4)
marketing["Spend"] = marketing["Spend"].round(2)

display(marketing.head())

# %% [markdown]
# # Part G — Final Validation

# %% [markdown]
# ## 31. Validate primary keys

# %%
pk_checks = {
    "customers": (customers, "Customer_ID"),
    "products": (products, "Product_ID"),
    "orders": (orders, "Order_ID"),
    "order_items": (order_items, "Order_Item_ID"),
    "returns": (returns, "Return_ID"),
    "marketing": (marketing, "Campaign_ID")
}

pk_results = []

for name, (df, key) in pk_checks.items():
    pk_results.append({
        "Dataset": name,
        "Rows": len(df),
        "Unique_Keys": df[key].nunique(dropna=True),
        "Missing_Keys": int(df[key].isna().sum()),
        "Duplicate_Keys": int(df[key].duplicated().sum())
    })

pk_results_df = pd.DataFrame(pk_results)
display(pk_results_df)

# %% [markdown]
# ## 32. Validate foreign keys

# %%
fk_results = []

def check_fk(child_name, child_df, child_col, parent_name, parent_df, parent_col):
    bad = (
        child_df[child_col]
        .dropna()
        .isin(parent_df[parent_col])
        .eq(False)
        .sum()
    )

    fk_results.append({
        "Child_Table": child_name,
        "Child_Key": child_col,
        "Parent_Table": parent_name,
        "Missing_References": int(bad)
    })

check_fk("orders", orders, "Customer_ID", "customers", customers, "Customer_ID")
check_fk("order_items", order_items, "Order_ID", "orders", orders, "Order_ID")
check_fk("order_items", order_items, "Product_ID", "products", products, "Product_ID")
check_fk("returns", returns, "Order_Item_ID", "order_items", order_items, "Order_Item_ID")
check_fk("returns", returns, "Order_ID", "orders", orders, "Order_ID")
check_fk("returns", returns, "Product_ID", "products", products, "Product_ID")

fk_results_df = pd.DataFrame(fk_results)
display(fk_results_df)

# %% [markdown]
# ## 33. Validate key business rules

# %%
validation = []

def add_validation(check, issues):
    validation.append({
        "Check": check,
        "Issues_Remaining": int(issues)
    })

add_validation(
    "Order item Quantity <= 0",
    (order_items["Quantity"] <= 0).sum()
)

add_validation(
    "Order item Unit_Price <= 0",
    (order_items["Unit_Price"] <= 0).sum()
)

add_validation(
    "Discount outside 0-1",
    (
        (order_items["Discount_Pct"] < 0)
        | (order_items["Discount_Pct"] > 1)
    ).sum()
)

expected_profit = (
    order_items["Net_Sales"]
    - order_items["Cost_Amount"]
)

add_validation(
    "Profit formula mismatch",
    (
        ~np.isclose(
            order_items["Profit"],
            expected_profit,
            atol=0.02,
            equal_nan=True
        )
    ).sum()
)

expected_gross = (
    order_items["Quantity"]
    * order_items["Unit_Price"]
)

add_validation(
    "Gross Sales formula mismatch",
    (
        ~np.isclose(
            order_items["Gross_Sales"],
            expected_gross,
            atol=0.02,
            equal_nan=True
        )
    ).sum()
)

add_validation(
    "Exact duplicate order-item rows",
    order_items.duplicated().sum()
)

validation_df = pd.DataFrame(validation)
display(validation_df)

# %% [markdown]
# ## 34. Compare raw vs cleaned row counts

# %%
ending_rows = {
    "customers": len(customers),
    "products": len(products),
    "orders": len(orders),
    "order_items": len(order_items),
    "returns": len(returns),
    "marketing": len(marketing)
}

row_comparison = pd.DataFrame({
    "Dataset": starting_rows.keys(),
    "Raw_Rows": starting_rows.values(),
    "Cleaned_Rows": ending_rows.values()
})

row_comparison["Rows_Removed"] = (
    row_comparison["Raw_Rows"]
    - row_comparison["Cleaned_Rows"]
)

display(row_comparison)

# %% [markdown]
# # Part H — Save Cleaned Files

# %% [markdown]
# ## 35. Save all cleaned datasets
#
# These files will be used later by SQL and Power BI.

# %%
customers.to_csv(
    CLEAN_DIR / "customers_clean.csv",
    index=False
)

products.to_csv(
    CLEAN_DIR / "products_clean.csv",
    index=False
)

orders.to_csv(
    CLEAN_DIR / "orders_clean.csv",
    index=False
)

order_items.to_csv(
    CLEAN_DIR / "order_items_clean.csv",
    index=False
)

returns.to_csv(
    CLEAN_DIR / "returns_clean.csv",
    index=False
)

marketing.to_csv(
    CLEAN_DIR / "marketing_clean.csv",
    index=False
)

print("Cleaned files saved successfully:")
for file in sorted(CLEAN_DIR.glob("*.csv")):
    print("-", file.name)

# %% [markdown]
# ## 36. Final cleaning summary

# %%
cleaning_summary = pd.DataFrame([
    ["Customer text standardized", "Completed"],
    ["City misspellings corrected", "Completed"],
    ["Missing customer opt-in handled", "Completed"],
    ["Product categories standardized", "Completed"],
    ["Missing brands handled", "Completed"],
    ["Order categories standardized", "Completed"],
    ["Invalid order dates removed", "Completed"],
    ["Missing shipping method handled", "Completed"],
    ["Duplicate order items removed", "Completed"],
    ["Invalid quantities repaired", "Completed"],
    ["Zero/missing prices repaired", "Completed"],
    ["Missing Product_ID rows removed", "Completed"],
    ["Financial columns recalculated", "Completed"],
    ["Return data standardized", "Completed"],
    ["Invalid/orphan returns removed", "Completed"],
    ["Marketing missing values repaired", "Completed"],
    ["Marketing KPIs recalculated", "Completed"],
    ["Primary keys validated", "Completed"],
    ["Foreign keys validated", "Completed"]
], columns=["Cleaning_Task", "Status"])

display(cleaning_summary)

# %% [markdown]
# # Conclusion
#
# The cleaned data is now ready for the next stages of the project.
#
# Cleaned files are located in:
#
# ```text
# data/cleaned/
# ```
#
# The next recommended notebook is:
#
# ```text
# 03_exploratory_analysis.ipynb
# ```
#
# In that notebook we will analyze:
#
# - Revenue and profit trends
# - Top and bottom categories
# - Product profitability
# - Customer purchasing behavior
# - New vs repeat customers
# - Sales by channel
# - Discount impact
# - Returns and refund trends
# - Regional performance
# - Marketing efficiency
#
# After EDA, we will load the cleaned files into **SQLite** and solve business questions with SQL before building the Power BI dashboard.
