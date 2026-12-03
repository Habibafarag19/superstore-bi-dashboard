"""Clean the raw Superstore Sales dataset -> data/superstore_clean.csv.

Source: https://github.com/curran/data (superstoreSales.csv), 8,399 real orders, 2009-2012.
Run:  python clean_data.py
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"

df = pd.read_csv(DATA / "raw_superstore.csv", encoding="latin-1")
n0 = len(df)

# 1) Tidy column names
df = df.rename(columns={
    "Row ID": "Row_ID", "Order ID": "Order_ID", "Order Date": "Order_Date", "Ship Date": "Ship_Date",
    "Order Priority": "Order_Priority", "Order Quantity": "Quantity", "Ship Mode": "Ship_Mode",
    "Unit Price": "Unit_Price", "Shipping Cost": "Shipping_Cost", "Customer Name": "Customer",
    "Customer Segment": "Segment", "Product Category": "Category", "Product Sub-Category": "Sub_Category",
    "Product Name": "Product",
})

# 2) Proper date types
df["Order_Date"] = pd.to_datetime(df["Order_Date"], format="%m/%d/%Y")
df["Ship_Date"] = pd.to_datetime(df["Ship_Date"], format="%m/%d/%Y")

# 3) Fix text problems (typo + corrupted characters + stray spaces)
df["Region"] = df["Region"].str.strip().replace({"Prarie": "Prairie"})
df["Product"] = df["Product"].str.replace("�", "", regex=False).str.replace(r"\s+", " ", regex=True).str.strip()
for c in ["Province", "Segment", "Category", "Sub_Category", "Ship_Mode", "Order_Priority", "Customer"]:
    df[c] = df[c].str.strip()

# 4) Remove duplicates / impossible rows
df = df.drop_duplicates()
df = df[(df["Sales"] > 0) & (df["Quantity"] > 0) & (df["Ship_Date"] >= df["Order_Date"])]

# 5) Drop the only column with missing values (Product_Base_Margin, 63 NaN) - not used in the dashboard
df = df.drop(columns=["Product Base Margin", "Product Container", "Row_ID"])

# 6) Derived business columns
df["Ship_Days"] = (df["Ship_Date"] - df["Order_Date"]).dt.days
df["Profit_Margin_Pct"] = (df["Profit"] / df["Sales"] * 100).round(2)
df[["Sales", "Profit", "Shipping_Cost", "Unit_Price"]] = df[["Sales", "Profit", "Shipping_Cost", "Unit_Price"]].round(2)

assert df.isna().sum().sum() == 0, "missing values remain"
df = df.sort_values("Order_Date").reset_index(drop=True)
df.to_csv(DATA / "superstore_clean.csv", index=False)
print(f"rows: {n0} -> {len(df)} | columns: {df.shape[1]} | missing: 0")
print(f"{df.Order_Date.min():%Y-%m-%d} -> {df.Order_Date.max():%Y-%m-%d}")
