"""Executive BI Dashboard - Superstore Sales (BIDM Assignment 3)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Superstore BI Dashboard", page_icon="📊", layout="wide")

TEMPLATE = "plotly_dark"
MARGIN_TARGET = 10.0   # business target: profit margin %
SHIP_TARGET = 2.0      # business target: average days to ship


# ----------------------------------------------------------------------
# Data (relative path + cache)
# ----------------------------------------------------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(
        Path(__file__).parent / "data" / "superstore_clean.csv",
        parse_dates=["Order_Date", "Ship_Date"],
    )
    df["Month"] = df["Order_Date"].dt.to_period("M").dt.to_timestamp()
    return df


def money(x: float) -> str:
    return f"${x / 1e6:,.2f}M" if abs(x) >= 1e6 else f"${x / 1e3:,.0f}K"


df = load_data()

# ----------------------------------------------------------------------
# Sidebar filters (OLAP slice / dice)
# ----------------------------------------------------------------------
st.sidebar.header("🔎 Filters")
min_d, max_d = df["Order_Date"].min().date(), df["Order_Date"].max().date()
date_range = st.sidebar.date_input("Order date range", (min_d, max_d), min_value=min_d, max_value=max_d)
regions = st.sidebar.multiselect("Region", sorted(df["Region"].unique()), default=sorted(df["Region"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
segments = st.sidebar.multiselect("Customer segment", sorted(df["Segment"].unique()), default=sorted(df["Segment"].unique()))

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Please select both a start and an end date.")
    st.stop()

start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])


def apply_filters(d: pd.DataFrame, s: pd.Timestamp, e: pd.Timestamp) -> pd.DataFrame:
    return d[
        d["Order_Date"].between(s, e)
        & d["Region"].isin(regions)
        & d["Category"].isin(categories)
        & d["Segment"].isin(segments)
    ]


f = apply_filters(df, start, end)

st.title("📊 Superstore — Executive BI Dashboard")
st.caption("Interactive OLAP-style analysis of 8,399 real orders (2009–2012): slice, dice, roll-up and drill-down with live filters.")

if f.empty:
    st.warning("No orders match the current filters. Please widen your selection.")
    st.stop()

# ----------------------------------------------------------------------
# KPI cards (deltas vs. previous equal-length period, or vs. targets)
# ----------------------------------------------------------------------
span = end - start
prev = apply_filters(df, start - span - pd.Timedelta(days=1), start - pd.Timedelta(days=1))


def pct_delta(cur: float, old: float):
    return None if old == 0 else f"{(cur / old - 1) * 100:+.1f}% vs prev. period"


sales, profit = f["Sales"].sum(), f["Profit"].sum()
margin = profit / sales * 100
orders = f["Order_ID"].nunique()
ship_days = f["Ship_Days"].mean()

d_sales = d_profit = d_orders = None
if not prev.empty:
    d_sales = pct_delta(sales, prev["Sales"].sum())
    d_profit = pct_delta(profit, prev["Profit"].sum())
    d_orders = pct_delta(orders, prev["Order_ID"].nunique())

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Sales", money(sales), d_sales)
k2.metric("Net Profit", money(profit), d_profit)
k3.metric("Profit Margin", f"{margin:.1f}%", f"{margin - MARGIN_TARGET:+.1f} pts vs {MARGIN_TARGET:.0f}% target")
k4.metric("Orders", f"{orders:,}", d_orders)
ship_gap = ship_days - SHIP_TARGET
k5.metric("Avg Ship Days", f"{ship_days:.1f}",
          "On target" if abs(ship_gap) < 0.05 else f"{ship_gap:+.1f} vs {SHIP_TARGET:.0f}-day target",
          delta_color="off" if abs(ship_gap) < 0.05 else "inverse")

# ----------------------------------------------------------------------
# Automated insights
# ----------------------------------------------------------------------
st.subheader("💡 Automated Insights")
by_region = f.groupby("Region").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Ship=("Ship_Days", "mean"))
by_region["Margin"] = by_region["Profit"] / by_region["Sales"] * 100
top = by_region["Sales"].idxmax()
st.success(f"🏆 **Top region:** {top} generates {money(by_region.loc[top, 'Sales'])} "
           f"({by_region.loc[top, 'Sales'] / sales * 100:.1f}% of sales) at a {by_region.loc[top, 'Margin']:.1f}% margin.")

by_sub = f.groupby(["Category", "Sub_Category"]).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).reset_index()
losers = by_sub[by_sub["Profit"] < -1000].sort_values("Profit")
if losers.empty:
    st.success("✅ No sub-category has a meaningful loss in the current selection.")
else:
    for _, r in losers.head(3).iterrows():
        st.warning(f"⚠️ **Action needed:** {r['Sub_Category']} ({r['Category']}) lost {money(-r['Profit'])} "
                   f"on {money(r['Sales'])} of sales. Review pricing, discounts and supplier cost.")

weak = by_region[by_region["Sales"] > by_region["Sales"].median()]["Margin"]
if len(by_region) > 1 and not weak.empty and weak.min() < MARGIN_TARGET:
    r = weak.idxmin()
    st.info(f"📉 **Margin watch:** {r} is a large region but earns only {weak.min():.1f}% margin "
            f"(target {MARGIN_TARGET:.0f}%).")

# ----------------------------------------------------------------------
# Visuals
# ----------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(["📈 Trend", "📊 Comparison", "🎯 Relationship", "🔍 Drill-Down"])

with tab1:
    monthly = f.groupby("Month", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    monthly["Margin_Pct"] = monthly["Profit"] / monthly["Sales"] * 100
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=monthly["Month"], y=monthly["Sales"], name="Sales ($)", marker_color="#3B82F6"), secondary_y=False)
    fig.add_trace(go.Scatter(x=monthly["Month"], y=monthly["Margin_Pct"], name="Margin %", mode="lines+markers",
                             line=dict(color="#10B981", width=3)), secondary_y=True)
    fig.update_layout(title="Monthly Sales vs. Profit Margin %", hovermode="x unified", template=TEMPLATE)
    fig.update_yaxes(title_text="Sales ($)", secondary_y=False)
    fig.update_yaxes(title_text="Margin %", secondary_y=True)
    st.plotly_chart(fig, width="stretch")

with tab2:
    c1, c2 = st.columns(2)
    sub = by_sub.sort_values("Profit")
    sub["Result"] = sub["Profit"].apply(lambda v: "Loss" if v < 0 else "Profit")
    fig = px.bar(sub, x="Profit", y="Sub_Category", orientation="h", color="Result", template=TEMPLATE,
                 color_discrete_map={"Profit": "#10B981", "Loss": "#EF4444"},
                 title="Profit by Sub-Category (sorted)", height=520)
    fig.update_layout(yaxis_title=None)
    c1.plotly_chart(fig, width="stretch")
    seg = f.groupby("Segment", as_index=False)["Sales"].sum()
    fig = px.pie(seg, names="Segment", values="Sales", hole=0.5, template=TEMPLATE, title="Sales Mix by Customer Segment")
    c2.plotly_chart(fig, width="stretch")

    st.markdown("**Region Scorecard**")
    trend = (f.groupby(["Region", "Month"])["Sales"].sum().groupby("Region")
             .apply(lambda s: (s.tail(6) / 1e3).round(1).tolist()))
    score = by_region.reset_index()
    score["Sales"] = score["Sales"] / 1e6
    score["Trend"] = score["Region"].map(trend)
    st.dataframe(
        score[["Region", "Sales", "Margin", "Ship", "Trend"]].sort_values("Sales", ascending=False),
        width="stretch", hide_index=True,
        column_config={
            "Sales": st.column_config.ProgressColumn("Sales ($M)", format="%.2f", min_value=0, max_value=float(score["Sales"].max())),
            "Margin": st.column_config.NumberColumn("Margin %", format="%.1f%%"),
            "Ship": st.column_config.NumberColumn("Avg Ship Days", format="%.1f"),
            "Trend": st.column_config.LineChartColumn("Last 6 Months ($K)"),
        },
    )

with tab3:
    fig = px.scatter(by_sub, x="Sales", y="Profit", size="Sales", color="Category", hover_name="Sub_Category",
                     trendline="ols", trendline_scope="overall", template=TEMPLATE,
                     title="Sales vs. Profit by Sub-Category (bubble = Sales, line = OLS trend)")
    fig.add_hline(y=0, line_dash="dot", line_color="#94A3B8")
    st.plotly_chart(fig, width="stretch")
    disc = f.assign(Discount_Pct=(f["Discount"] * 100).round(0)).groupby("Discount_Pct", as_index=False).agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    disc["Margin_Pct"] = disc["Profit"] / disc["Sales"] * 100
    fig = px.line(disc, x="Discount_Pct", y="Margin_Pct", markers=True, template=TEMPLATE,
                  title="Does a bigger discount hurt margin?", labels={"Discount_Pct": "Discount %", "Margin_Pct": "Margin %"})
    st.plotly_chart(fig, width="stretch")

with tab4:
    fig = px.sunburst(f, path=["Region", "Category", "Segment"], values="Sales", template=TEMPLATE,
                      title="Click to drill: Region → Category → Segment", height=600)
    st.plotly_chart(fig, width="stretch")
    st.markdown("**Order Explorer (latest 500 rows)**")
    st.dataframe(
        f.sort_values("Order_Date", ascending=False)
         [["Order_Date", "Order_ID", "Region", "Category", "Sub_Category", "Segment", "Sales", "Profit", "Discount", "Ship_Days"]]
         .head(500),
        width="stretch", hide_index=True)

# ----------------------------------------------------------------------
# Download
# ----------------------------------------------------------------------
st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=f.drop(columns=["Month"]).to_csv(index=False).encode("utf-8"),
    file_name="superstore_filtered.csv",
    mime="text/csv",
)
