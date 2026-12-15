#!/usr/bin/env python3
"""
NovaCart E-Commerce Analytics — Exploratory analysis and report exports

Python export of notebooks/03_exploratory_analysis.ipynb.
Run from the repository root:
    python scripts/03_exploratory_analysis.py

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
# ## Notebook 03 — Exploratory Data Analysis
#
# This notebook uses the cleaned datasets created in `02_data_cleaning.ipynb`.
#
# ### Main business questions
#
# We will answer:
#
# - How much revenue and profit did the business generate?
# - How are revenue and profit trending over time?
# - Which categories and products perform best?
# - Which products generate strong sales but weak profit?
# - Which customer segments create the most value?
# - How many customers are repeat customers?
# - Which acquisition channels perform best?
# - How do discounts affect profitability?
# - Which products/categories have high return rates?
# - Which cities generate the most sales?
# - How efficient are the marketing channels?
# - What insights should management act on?
#
# The goal is to produce insights that can later be recreated in Power BI.

# %% [markdown]
# ## 1. Import libraries

# %%
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)
display(pd.set_option("display.float_format", lambda x: f"{x:,.2f}"))

# %% [markdown]
# ## 2. Load cleaned datasets

# %%
PROJECT_ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
CLEAN_DIR = PROJECT_ROOT / "data" / "cleaned"

customers = pd.read_csv(
    CLEAN_DIR / "customers_clean.csv",
    parse_dates=["Signup_Date"]
)

products = pd.read_csv(
    CLEAN_DIR / "products_clean.csv"
)

orders = pd.read_csv(
    CLEAN_DIR / "orders_clean.csv",
    parse_dates=["Order_Date", "Ship_Date"]
)

order_items = pd.read_csv(
    CLEAN_DIR / "order_items_clean.csv"
)

returns = pd.read_csv(
    CLEAN_DIR / "returns_clean.csv",
    parse_dates=["Return_Date"]
)

marketing = pd.read_csv(
    CLEAN_DIR / "marketing_clean.csv",
    parse_dates=["Month"]
)

print("Clean datasets loaded successfully.")

# %% [markdown]
# ## 3. Dataset overview

# %%
overview = pd.DataFrame({
    "Dataset": ["customers", "products", "orders", "order_items", "returns", "marketing"],
    "Rows": [
        len(customers),
        len(products),
        len(orders),
        len(order_items),
        len(returns),
        len(marketing)
    ],
    "Columns": [
        customers.shape[1],
        products.shape[1],
        orders.shape[1],
        order_items.shape[1],
        returns.shape[1],
        marketing.shape[1]
    ]
})

display(overview)

# %% [markdown]
# # Part A — Build Analysis Tables

# %% [markdown]
# ## 4. Create transaction-level analysis table
#
# We combine order items with orders, customers, and products.
#
# This will be the primary dataframe for most EDA.

# %%
sales = (
    order_items
    .merge(
        orders,
        on="Order_ID",
        how="left"
    )
    .merge(
        customers,
        on="Customer_ID",
        how="left"
    )
    .merge(
        products,
        on="Product_ID",
        how="left",
        suffixes=("", "_Product")
    )
)

print("Sales analysis rows:", len(sales))
display(sales.head())

# %% [markdown]
# ## 5. Add useful time columns

# %%
sales["Year"] = sales["Order_Date"].dt.year
sales["Month"] = sales["Order_Date"].dt.month
sales["Month_Name"] = sales["Order_Date"].dt.month_name()
sales["Year_Month"] = sales["Order_Date"].dt.to_period("M").astype(str)
sales["Quarter"] = "Q" + sales["Order_Date"].dt.quarter.astype(str)
sales["Day_Name"] = sales["Order_Date"].dt.day_name()

display(
    sales[
        ["Order_Date", "Year", "Month", "Month_Name", "Year_Month", "Quarter", "Day_Name"]
    ].head()
)

# %% [markdown]
# # Part B — Executive KPIs

# %% [markdown]
# ## 6. Calculate headline KPIs

# %%
completed_sales = sales[sales["Order_Status"] == "Completed"].copy()

total_revenue = completed_sales["Net_Sales"].sum()
total_profit = completed_sales["Profit"].sum()
total_orders = completed_sales["Order_ID"].nunique()
total_customers = completed_sales["Customer_ID"].nunique()
units_sold = completed_sales["Quantity"].sum()

profit_margin = total_profit / total_revenue if total_revenue else np.nan
average_order_value = total_revenue / total_orders if total_orders else np.nan
revenue_per_customer = total_revenue / total_customers if total_customers else np.nan

kpis = pd.DataFrame({
    "KPI": [
        "Total Revenue",
        "Total Profit",
        "Profit Margin %",
        "Completed Orders",
        "Active Customers",
        "Units Sold",
        "Average Order Value",
        "Revenue per Customer"
    ],
    "Value": [
        total_revenue,
        total_profit,
        profit_margin * 100,
        total_orders,
        total_customers,
        units_sold,
        average_order_value,
        revenue_per_customer
    ]
})

display(kpis)

# %% [markdown]
# ## 7. Print management-style KPI summary

# %%
print(f"Total Revenue: ${total_revenue:,.2f}")
print(f"Total Profit: ${total_profit:,.2f}")
print(f"Profit Margin: {profit_margin:.2%}")
print(f"Completed Orders: {total_orders:,}")
print(f"Active Customers: {total_customers:,}")
print(f"Units Sold: {units_sold:,}")
print(f"Average Order Value: ${average_order_value:,.2f}")
print(f"Revenue per Customer: ${revenue_per_customer:,.2f}")

# %% [markdown]
# # Part C — Revenue and Profit Trends

# %% [markdown]
# ## 8. Monthly revenue and profit

# %%
monthly = (
    completed_sales
    .groupby("Year_Month", as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order_ID", "nunique"),
        Customers=("Customer_ID", "nunique")
    )
)

monthly["Profit_Margin"] = monthly["Profit"] / monthly["Revenue"]

display(monthly.head())

# %% [markdown]
# ## 9. Revenue trend chart

# %%
plt.figure(figsize=(12, 5))
plt.plot(monthly["Year_Month"], monthly["Revenue"], marker="o")
plt.title("Monthly Revenue Trend")
plt.xlabel("Month")
plt.ylabel("Revenue")
plt.xticks(rotation=90)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 10. Profit trend chart

# %%
plt.figure(figsize=(12, 5))
plt.plot(monthly["Year_Month"], monthly["Profit"], marker="o")
plt.title("Monthly Profit Trend")
plt.xlabel("Month")
plt.ylabel("Profit")
plt.xticks(rotation=90)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 11. Year-over-year summary

# %%
yearly = (
    completed_sales
    .groupby("Year", as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order_ID", "nunique"),
        Customers=("Customer_ID", "nunique")
    )
)

yearly["Profit_Margin"] = yearly["Profit"] / yearly["Revenue"]
yearly["Revenue_Growth_%"] = yearly["Revenue"].pct_change() * 100
yearly["Profit_Growth_%"] = yearly["Profit"].pct_change() * 100

display(yearly)

# %% [markdown]
# # Part D — Category and Product Performance

# %% [markdown]
# ## 12. Category performance

# %%
category_performance = (
    completed_sales
    .groupby("Category", as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Units=("Quantity", "sum"),
        Orders=("Order_ID", "nunique")
    )
)

category_performance["Profit_Margin"] = (
    category_performance["Profit"] / category_performance["Revenue"]
)

category_performance = category_performance.sort_values(
    "Revenue",
    ascending=False
)

display(category_performance)

# %% [markdown]
# ## 13. Revenue by category

# %%
plt.figure(figsize=(10, 5))
plt.bar(
    category_performance["Category"],
    category_performance["Revenue"]
)
plt.title("Revenue by Category")
plt.xlabel("Category")
plt.ylabel("Revenue")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 14. Profit margin by category

# %%
margin_by_category = category_performance.sort_values(
    "Profit_Margin",
    ascending=False
)

plt.figure(figsize=(10, 5))
plt.bar(
    margin_by_category["Category"],
    margin_by_category["Profit_Margin"] * 100
)
plt.title("Profit Margin by Category")
plt.xlabel("Category")
plt.ylabel("Profit Margin (%)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 15. Top 15 products by revenue

# %%
product_performance = (
    completed_sales
    .groupby(
        ["Product_ID", "Product_Name", "Category"],
        as_index=False
    )
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Units=("Quantity", "sum"),
        Orders=("Order_ID", "nunique")
    )
)

product_performance["Profit_Margin"] = (
    product_performance["Profit"]
    / product_performance["Revenue"]
)

top_products = product_performance.nlargest(
    15,
    "Revenue"
)

display(top_products)

# %% [markdown]
# ## 16. Top products chart

# %%
plot_df = top_products.sort_values("Revenue")

plt.figure(figsize=(10, 7))
plt.barh(
    plot_df["Product_Name"],
    plot_df["Revenue"]
)
plt.title("Top 15 Products by Revenue")
plt.xlabel("Revenue")
plt.ylabel("Product")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 17. High-revenue but low-margin products
#
# This is a useful business question because high sales do not always mean good profitability.

# %%
revenue_threshold = product_performance["Revenue"].quantile(0.75)
margin_threshold = product_performance["Profit_Margin"].median()

high_revenue_low_margin = (
    product_performance[
        (product_performance["Revenue"] >= revenue_threshold)
        & (product_performance["Profit_Margin"] < margin_threshold)
    ]
    .sort_values("Revenue", ascending=False)
)

display(high_revenue_low_margin.head(20))

# %% [markdown]
# # Part E — Customer Analysis

# %% [markdown]
# ## 18. Customer value table

# %%
customer_value = (
    completed_sales
    .groupby("Customer_ID", as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order_ID", "nunique"),
        Units=("Quantity", "sum"),
        Last_Order=("Order_Date", "max"),
        First_Order=("Order_Date", "min")
    )
)

customer_value["Average_Order_Value"] = (
    customer_value["Revenue"]
    / customer_value["Orders"]
)

display(
    customer_value.sort_values(
        "Revenue",
        ascending=False
    ).head(20)
)

# %% [markdown]
# ## 19. Repeat customer rate

# %%
customer_order_counts = (
    completed_sales
    .groupby("Customer_ID")["Order_ID"]
    .nunique()
)

repeat_customers = (customer_order_counts > 1).sum()
one_time_customers = (customer_order_counts == 1).sum()
active_customers = len(customer_order_counts)

repeat_customer_rate = (
    repeat_customers / active_customers
    if active_customers
    else np.nan
)

print(f"Active customers: {active_customers:,}")
print(f"Repeat customers: {repeat_customers:,}")
print(f"One-time customers: {one_time_customers:,}")
print(f"Repeat customer rate: {repeat_customer_rate:.2%}")

# %% [markdown]
# ## 20. Revenue by customer segment

# %%
segment_performance = (
    completed_sales
    .groupby("Customer_Segment", as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Customers=("Customer_ID", "nunique"),
        Orders=("Order_ID", "nunique")
    )
)

segment_performance["Revenue_Per_Customer"] = (
    segment_performance["Revenue"]
    / segment_performance["Customers"]
)

segment_performance["Average_Order_Value"] = (
    segment_performance["Revenue"]
    / segment_performance["Orders"]
)

display(segment_performance)

# %% [markdown]
# ## 21. New vs returning customers by month

# %%
customer_first_order = (
    completed_sales
    .groupby("Customer_ID")["Order_Date"]
    .min()
)

customer_first_order.name = "First_Order_Date"

completed_sales = completed_sales.merge(
    customer_first_order,
    on="Customer_ID",
    how="left"
)

completed_sales["Customer_Type"] = np.where(
    completed_sales["Order_Date"]
    == completed_sales["First_Order_Date"],
    "New",
    "Returning"
)

new_returning = (
    completed_sales
    .groupby(
        ["Year_Month", "Customer_Type"],
        as_index=False
    )
    .agg(
        Customers=("Customer_ID", "nunique"),
        Revenue=("Net_Sales", "sum")
    )
)

display(new_returning.head())

# %% [markdown]
# # Part F — Channel Performance

# %% [markdown]
# ## 22. Revenue and profit by acquisition channel

# %%
channel_performance = (
    completed_sales
    .groupby("Channel", as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order_ID", "nunique"),
        Customers=("Customer_ID", "nunique")
    )
)

channel_performance["Profit_Margin"] = (
    channel_performance["Profit"]
    / channel_performance["Revenue"]
)

channel_performance["Average_Order_Value"] = (
    channel_performance["Revenue"]
    / channel_performance["Orders"]
)

display(
    channel_performance.sort_values(
        "Revenue",
        ascending=False
    )
)

# %% [markdown]
# ## 23. Channel revenue chart

# %%
channel_plot = channel_performance.sort_values(
    "Revenue",
    ascending=False
)

plt.figure(figsize=(10, 5))
plt.bar(
    channel_plot["Channel"],
    channel_plot["Revenue"]
)
plt.title("Revenue by Acquisition Channel")
plt.xlabel("Channel")
plt.ylabel("Revenue")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# %% [markdown]
# # Part G — Discount Analysis

# %% [markdown]
# ## 24. Create discount bands

# %%
discount_analysis = completed_sales.copy()

discount_analysis["Discount_Band"] = pd.cut(
    discount_analysis["Discount_Pct"],
    bins=[-0.001, 0, 0.05, 0.10, 0.15, 0.20, 1],
    labels=[
        "0%",
        "1-5%",
        "6-10%",
        "11-15%",
        "16-20%",
        "20%+"
    ]
)

discount_summary = (
    discount_analysis
    .groupby("Discount_Band", observed=True, as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Units=("Quantity", "sum"),
        Orders=("Order_ID", "nunique")
    )
)

discount_summary["Profit_Margin"] = (
    discount_summary["Profit"]
    / discount_summary["Revenue"]
)

display(discount_summary)

# %% [markdown]
# ## 25. Discount vs profit margin

# %%
plt.figure(figsize=(9, 5))
plt.plot(
    discount_summary["Discount_Band"].astype(str),
    discount_summary["Profit_Margin"] * 100,
    marker="o"
)
plt.title("Profit Margin by Discount Band")
plt.xlabel("Discount Band")
plt.ylabel("Profit Margin (%)")
plt.tight_layout()
plt.show()

# %% [markdown]
# # Part H — Returns Analysis

# %% [markdown]
# ## 26. Build return-enriched table

# %%
returns_enriched = (
    returns
    .merge(
        order_items[
            [
                "Order_Item_ID",
                "Order_ID",
                "Product_ID",
                "Quantity",
                "Net_Sales",
                "Profit"
            ]
        ],
        on=["Order_Item_ID", "Order_ID", "Product_ID"],
        how="left"
    )
    .merge(
        products[
            [
                "Product_ID",
                "Product_Name",
                "Category",
                "Subcategory"
            ]
        ],
        on="Product_ID",
        how="left"
    )
)

display(returns_enriched.head())

# %% [markdown]
# ## 27. Overall return KPIs

# %%
returned_items = returns["Order_Item_ID"].nunique()
sold_items = order_items["Order_Item_ID"].nunique()

return_rate = (
    returned_items / sold_items
    if sold_items
    else np.nan
)

total_refunds = returns["Refund_Amount"].sum()

print(f"Returned order items: {returned_items:,}")
print(f"Sold order items: {sold_items:,}")
print(f"Return rate: {return_rate:.2%}")
print(f"Total refunds: ${total_refunds:,.2f}")

# %% [markdown]
# ## 28. Return reasons

# %%
return_reasons = (
    returns
    .groupby("Return_Reason", as_index=False)
    .agg(
        Returns=("Return_ID", "count"),
        Refund_Amount=("Refund_Amount", "sum")
    )
    .sort_values("Returns", ascending=False)
)

display(return_reasons)

# %% [markdown]
# ## 29. Return rate by category

# %%
sold_by_category = (
    completed_sales
    .groupby("Category")["Order_Item_ID"]
    .nunique()
)

returned_by_category = (
    returns_enriched
    .groupby("Category")["Order_Item_ID"]
    .nunique()
)

return_category = pd.DataFrame({
    "Sold_Items": sold_by_category,
    "Returned_Items": returned_by_category
}).fillna(0)

return_category["Return_Rate"] = (
    return_category["Returned_Items"]
    / return_category["Sold_Items"]
)

return_category = (
    return_category
    .reset_index()
    .sort_values("Return_Rate", ascending=False)
)

display(return_category)

# %% [markdown]
# ## 30. Return-rate chart

# %%
plt.figure(figsize=(10, 5))
plt.bar(
    return_category["Category"],
    return_category["Return_Rate"] * 100
)
plt.title("Return Rate by Category")
plt.xlabel("Category")
plt.ylabel("Return Rate (%)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# %% [markdown]
# # Part I — Geographic Analysis

# %% [markdown]
# ## 31. Sales by city

# %%
city_performance = (
    completed_sales
    .groupby(["City", "State"], as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order_ID", "nunique"),
        Customers=("Customer_ID", "nunique")
    )
)

city_performance["Profit_Margin"] = (
    city_performance["Profit"]
    / city_performance["Revenue"]
)

display(
    city_performance.sort_values(
        "Revenue",
        ascending=False
    ).head(20)
)

# %% [markdown]
# ## 32. Top 10 cities chart

# %%
top_cities = (
    city_performance
    .sort_values("Revenue", ascending=False)
    .head(10)
    .sort_values("Revenue")
)

plt.figure(figsize=(9, 6))
plt.barh(
    top_cities["City"],
    top_cities["Revenue"]
)
plt.title("Top 10 Cities by Revenue")
plt.xlabel("Revenue")
plt.ylabel("City")
plt.tight_layout()
plt.show()

# %% [markdown]
# # Part J — Marketing Analysis

# %% [markdown]
# ## 33. Marketing efficiency by channel

# %%
marketing_channel = (
    marketing
    .groupby("Channel", as_index=False)
    .agg(
        Spend=("Spend", "sum"),
        Impressions=("Impressions", "sum"),
        Clicks=("Clicks", "sum"),
        Attributed_Orders=("Attributed_Orders", "sum")
    )
)

marketing_channel["CTR"] = (
    marketing_channel["Clicks"]
    / marketing_channel["Impressions"]
)

marketing_channel["Conversion_Rate"] = (
    marketing_channel["Attributed_Orders"]
    / marketing_channel["Clicks"]
)

marketing_channel["Cost_Per_Click"] = (
    marketing_channel["Spend"]
    / marketing_channel["Clicks"]
)

marketing_channel["Cost_Per_Attributed_Order"] = (
    marketing_channel["Spend"]
    / marketing_channel["Attributed_Orders"]
)

display(
    marketing_channel.sort_values(
        "Cost_Per_Attributed_Order"
    )
)

# %% [markdown]
# ## 34. Compare marketing spend with sales by channel
#
# This is not a perfect attribution model, but it is useful for directional portfolio analysis.

# %%
sales_channel_revenue = (
    completed_sales
    .groupby("Channel", as_index=False)
    .agg(
        Sales_Revenue=("Net_Sales", "sum"),
        Sales_Profit=("Profit", "sum")
    )
)

marketing_sales = marketing_channel.merge(
    sales_channel_revenue,
    on="Channel",
    how="left"
)

marketing_sales["Revenue_to_Spend"] = (
    marketing_sales["Sales_Revenue"]
    / marketing_sales["Spend"]
)

display(
    marketing_sales.sort_values(
        "Revenue_to_Spend",
        ascending=False
    )
)

# %% [markdown]
# # Part K — Operational Analysis

# %% [markdown]
# ## 35. Shipping performance

# %%
shipping_analysis = orders[
    orders["Order_Status"] == "Completed"
].copy()

shipping_analysis["Shipping_Days"] = (
    shipping_analysis["Ship_Date"]
    - shipping_analysis["Order_Date"]
).dt.days

shipping_summary = (
    shipping_analysis
    .groupby("Shipping_Method", as_index=False)
    .agg(
        Orders=("Order_ID", "nunique"),
        Average_Shipping_Days=("Shipping_Days", "mean"),
        Median_Shipping_Days=("Shipping_Days", "median")
    )
)

display(shipping_summary)

# %% [markdown]
# ## 36. Sales by day of week

# %%
day_order = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

day_performance = (
    completed_sales
    .groupby("Day_Name", as_index=False)
    .agg(
        Revenue=("Net_Sales", "sum"),
        Orders=("Order_ID", "nunique")
    )
)

day_performance["Day_Name"] = pd.Categorical(
    day_performance["Day_Name"],
    categories=day_order,
    ordered=True
)

day_performance = day_performance.sort_values("Day_Name")
display(day_performance)

# %% [markdown]
# # Part L — Management Insight Tables

# %% [markdown]
# ## 37. Best and weakest categories

# %%
best_revenue_category = (
    category_performance
    .sort_values("Revenue", ascending=False)
    .iloc[0]
)

best_margin_category = (
    category_performance
    .sort_values("Profit_Margin", ascending=False)
    .iloc[0]
)

lowest_margin_category = (
    category_performance
    .sort_values("Profit_Margin")
    .iloc[0]
)

print(
    "Highest revenue category:",
    best_revenue_category["Category"],
    f"(${best_revenue_category['Revenue']:,.2f})"
)

print(
    "Highest margin category:",
    best_margin_category["Category"],
    f"({best_margin_category['Profit_Margin']:.2%})"
)

print(
    "Lowest margin category:",
    lowest_margin_category["Category"],
    f"({lowest_margin_category['Profit_Margin']:.2%})"
)

# %% [markdown]
# ## 38. Top customers

# %%
top_customers = (
    customer_value
    .sort_values("Revenue", ascending=False)
    .head(20)
)

display(top_customers)

# %% [markdown]
# ## 39. Top return-risk products
#
# We calculate return rate at product level and only include products with a reasonable sales volume.

# %%
sold_by_product = (
    completed_sales
    .groupby(
        ["Product_ID", "Product_Name", "Category"]
    )["Order_Item_ID"]
    .nunique()
)

returned_by_product = (
    returns_enriched
    .groupby(
        ["Product_ID", "Product_Name", "Category"]
    )["Order_Item_ID"]
    .nunique()
)

product_returns = pd.concat(
    [
        sold_by_product.rename("Sold_Items"),
        returned_by_product.rename("Returned_Items")
    ],
    axis=1
).fillna(0)

product_returns["Return_Rate"] = (
    product_returns["Returned_Items"]
    / product_returns["Sold_Items"]
)

product_returns = (
    product_returns
    .reset_index()
)

high_volume_return_risk = (
    product_returns[
        product_returns["Sold_Items"] >= 50
    ]
    .sort_values("Return_Rate", ascending=False)
    .head(20)
)

display(high_volume_return_risk)

# %% [markdown]
# # Part M — Export Analysis Tables

# %% [markdown]
# ## 40. Save important analysis outputs
#
# These summary tables can later be used for:
#
# - SQL cross-checking
# - Power BI validation
# - README documentation
# - Fiverr portfolio screenshots

# %%
REPORT_DIR = PROJECT_ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

monthly.to_csv(
    REPORT_DIR / "monthly_performance.csv",
    index=False
)

category_performance.to_csv(
    REPORT_DIR / "category_performance.csv",
    index=False
)

product_performance.to_csv(
    REPORT_DIR / "product_performance.csv",
    index=False
)

customer_value.to_csv(
    REPORT_DIR / "customer_value.csv",
    index=False
)

channel_performance.to_csv(
    REPORT_DIR / "channel_performance.csv",
    index=False
)

return_category.to_csv(
    REPORT_DIR / "return_rate_by_category.csv",
    index=False
)

marketing_sales.to_csv(
    REPORT_DIR / "marketing_channel_performance.csv",
    index=False
)

print("Analysis tables exported to:", REPORT_DIR.resolve())

# %% [markdown]
# # Final Step — Portfolio Insight Checklist
#
# After running the notebook, record the actual values for these questions:
#
# 1. What is total revenue?
# 2. What is total profit?
# 3. What is overall profit margin?
# 4. What is average order value?
# 5. Which year grew faster?
# 6. Which category generates the most revenue?
# 7. Which category has the highest profit margin?
# 8. Which category has the highest return rate?
# 9. What percentage of customers are repeat buyers?
# 10. Which customer segment has the highest revenue per customer?
# 11. Which acquisition channel generates the most revenue?
# 12. How does deeper discounting affect profit margin?
# 13. Which cities generate the most revenue?
# 14. Which marketing channel has the lowest cost per attributed order?
# 15. Which high-volume products have unusually high return rates?
#
# These answers will become the management insights on the final Power BI dashboard and project README.
