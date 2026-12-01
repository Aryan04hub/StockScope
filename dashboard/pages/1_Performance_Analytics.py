
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from sqlalchemy import text
from src.database.connection import engine


st.set_page_config(
    page_title="Performance Analytics | StockScope",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Performance Analytics")
st.caption("Historical returns, cumulative growth and comparative performance")


# --------------------------------------------------
# LOAD DATA DIRECTLY FROM MYSQL
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_prices():
    query = """
        SELECT
            s.symbol,
            p.trade_date,
            p.close_price
        FROM daily_stock_prices p
        JOIN stocks s
            ON p.stock_id = s.stock_id
        ORDER BY p.trade_date, s.symbol
    """

    with engine.connect() as connection:
        return pd.read_sql(
            text(query),
            connection,
            parse_dates=["trade_date"],
        )


try:
    data = load_prices()
except Exception as error:
    st.error("Unable to load market data from MySQL.")
    st.exception(error)
    st.stop()


if data.empty:
    st.warning("No market data available.")
    st.stop()


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Performance Filters")

symbols = data["symbol"].unique().tolist()

selected_symbols = st.sidebar.multiselect(
    "Select instruments",
    symbols,
    default=symbols,
)

min_date = data["trade_date"].min().date()
max_date = data["trade_date"].max().date()

date_range = st.sidebar.date_input(
    "Analysis period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if not selected_symbols:
    st.warning("Select at least one instrument.")
    st.stop()

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Select both start and end dates.")
    st.stop()

start_date, end_date = date_range

if start_date > end_date:
    st.error("Invalid date range.")
    st.stop()


filtered = data[
    data["symbol"].isin(selected_symbols)
].copy()

filtered = filtered[
    filtered["trade_date"].dt.date.between(
        start_date, end_date
    )
].copy()

if filtered.empty:
    st.warning("No data available for these filters.")
    st.stop()


# --------------------------------------------------
# CALCULATE DAILY AND CUMULATIVE RETURNS
# --------------------------------------------------

filtered = filtered.sort_values(["symbol", "trade_date"])

filtered["daily_return_pct"] = (
    filtered.groupby("symbol")["close_price"]
    .pct_change() * 100
)

filtered["cumulative_return_pct"] = (
    filtered.groupby("symbol")["close_price"]
    .transform(lambda x: (x / x.iloc[0] - 1) * 100)
)


# --------------------------------------------------
# PERFORMANCE SUMMARY
# --------------------------------------------------

summary = (
    filtered.groupby("symbol")
    .agg(
        starting_price=("close_price", "first"),
        latest_price=("close_price", "last"),
        observations=("close_price", "count"),
    )
    .reset_index()
)

summary["total_return_pct"] = (
    summary["latest_price"]
    / summary["starting_price"] - 1
) * 100

summary["total_return_pct"] = summary["total_return_pct"].round(2)


st.subheader("Performance Summary")

columns = st.columns(len(summary))

for column, (_, row) in zip(columns, summary.iterrows()):
    column.metric(
        row["symbol"],
        f"{row['total_return_pct']:+.2f}%",
        f"₹{row['latest_price']:,.2f}",
    )


# --------------------------------------------------
# CUMULATIVE RETURN CHART
# --------------------------------------------------

st.divider()
st.subheader("Cumulative Return Comparison")

fig = px.line(
    filtered,
    x="trade_date",
    y="cumulative_return_pct",
    color="symbol",
    labels={
        "trade_date": "Trading Date",
        "cumulative_return_pct": "Cumulative Return (%)",
        "symbol": "Instrument",
    },
    title="Cumulative Returns Since Selected Start Date",
)

fig.add_hline(
    y=0,
    line_dash="dash",
    line_color="gray",
)

fig.update_layout(
    hovermode="x unified",
    legend_title="Instrument",
)

st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------
# GROWTH OF ₹10,000
# --------------------------------------------------

st.subheader("Investment Growth Simulator")

initial_investment = st.number_input(
    "Initial investment (₹)",
    min_value=1000,
    max_value=10000000,
    value=10000,
    step=1000,
)

growth = filtered.copy()

growth["investment_value"] = (
    growth.groupby("symbol")["close_price"]
    .transform(
        lambda x: initial_investment * x / x.iloc[0]
    )
)

growth_chart = px.line(
    growth,
    x="trade_date",
    y="investment_value",
    color="symbol",
    title=f"Historical Growth of ₹{initial_investment:,.0f}",
    labels={
        "trade_date": "Date",
        "investment_value": "Investment Value (₹)",
        "symbol": "Instrument",
    },
)

growth_chart.update_layout(hovermode="x unified")

st.plotly_chart(growth_chart, use_container_width=True)


# --------------------------------------------------
# MONTHLY RETURNS
# --------------------------------------------------

st.divider()
st.subheader("Monthly Returns")

monthly = filtered.copy()

monthly["year"] = monthly["trade_date"].dt.year
monthly["month"] = monthly["trade_date"].dt.month

month_end = (
    monthly.sort_values("trade_date")
    .groupby(["symbol", "year", "month"], as_index=False)
    .tail(1)
    .sort_values(["symbol", "trade_date"])
)

month_end["monthly_return_pct"] = (
    month_end.groupby("symbol")["close_price"]
    .pct_change() * 100
)

monthly_chart = px.bar(
    month_end.dropna(subset=["monthly_return_pct"]),
    x="trade_date",
    y="monthly_return_pct",
    color="symbol",
    barmode="group",
    title="Monthly Returns by Instrument",
    labels={
        "trade_date": "Month",
        "monthly_return_pct": "Monthly Return (%)",
        "symbol": "Instrument",
    },
)

st.plotly_chart(monthly_chart, use_container_width=True)


# --------------------------------------------------
# ANNUAL RETURNS
# --------------------------------------------------

st.subheader("Annual Returns")

annual = filtered.copy()

annual["year"] = annual["trade_date"].dt.year

year_end = (
    annual.sort_values("trade_date")
    .groupby(["symbol", "year"], as_index=False)
    .tail(1)
    .sort_values(["symbol", "year"])
)

year_end["annual_return_pct"] = (
    year_end.groupby("symbol")["close_price"]
    .pct_change() * 100
)

annual_chart = px.bar(
    year_end.dropna(subset=["annual_return_pct"]),
    x="year",
    y="annual_return_pct",
    color="symbol",
    barmode="group",
    title="Annual Returns by Instrument",
    labels={
        "year": "Year",
        "annual_return_pct": "Annual Return (%)",
        "symbol": "Instrument",
    },
)

st.plotly_chart(annual_chart, use_container_width=True)


# --------------------------------------------------
# PERFORMANCE TABLE
# --------------------------------------------------

st.divider()
st.subheader("Performance Data Table")

st.dataframe(
    summary,
    use_container_width=True,
    hide_index=True,
)

st.caption(
    "Returns are calculated from adjusted historical closing prices. "
    "Dividends, taxes and transaction costs are excluded from the "
    "investment growth simulation."
)
