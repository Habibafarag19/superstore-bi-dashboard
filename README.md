# 📊 Superstore — Executive BI Dashboard

An interactive Streamlit + Plotly dashboard for analysing sales, profit and shipping performance of a retail company (8,399 real orders, 2009–2012). Built for **BIDM – Section 5, Assignment 3**.

🔗 **Live app:** _paste your Streamlit Community Cloud URL here_

![Dashboard screenshot](screenshot.png)

## Features
- **4 live filters (OLAP slice & dice):** order date range, region, category, customer segment — with empty-state handling (no crashes on empty selections).
- **5 KPI cards** with period-over-period deltas and targets (Sales, Profit, Margin vs 10% target, Orders, Avg Ship Days).
- **4 interactive Plotly views:**
  - *Trend:* dual-axis monthly sales vs. profit margin %
  - *Comparison:* sorted profit by sub-category (losses in red), segment donut, region scorecard with sparklines
  - *Relationship:* sales vs. profit bubble scatter with OLS trendline, and margin by discount level
  - *Drill-down:* Region → Category → Segment sunburst + order explorer
- **Automated insights** (top region, loss-making products, low-margin regions) and **filtered CSV download**.

## Dataset
Superstore Sales — 8,399 order lines, Jan 2009 – Dec 2012 ([source](https://github.com/curran/data)).
`clean_data.py` produces `data/superstore_clean.csv` from `data/raw_superstore.csv`:
fixed a typo (`Prarie` → `Prairie`), removed corrupted characters, parsed dates, standardised column names, dropped the one column with missing values, validated no duplicates, and added `Ship_Days` and `Profit_Margin_Pct`.

## Run locally
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Project structure
├── app.py # Streamlit dashboard
├── clean_data.py # data cleaning script
├── requirements.txt
├── .streamlit/config.toml # custom dark theme
└── data/
├── raw_superstore.csv
└── superstore_clean.csv

## Business recommendations
1. **Cap discounts at 10%.** Orders discounted above 10% run at a **-21% margin**, while orders with 0–3% discount earn **13.4%**. A discount approval rule is the fastest profit fix.
2. **Fix or reprice Tables and Bookcases.** Tables lost **$99K** (-5.2% margin) and Bookcases lost **$34K** (-4.1%), which drags Furniture down to a 2.3% margin vs. ~14–15% for Technology and Office Supplies. Review supplier cost, pricing and returns before pushing more volume.
3. **Reduce Delivery Truck dependence.** Delivery Truck carries $6.2M of sales at only a **4.3% margin** (vs. 12–15% for air shipping), mostly bulky furniture. Negotiate freight rates or add a shipping surcharge for large items.
4. **Review the West region.** West is the largest region ($3.6M, 24% of sales) but earns only **8.3% margin**, below the 10% target, mainly because Furniture there runs at 2.6%.

## Tech stack
Python · Streamlit · Plotly · pandas · statsmodels