
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sqlalchemy import text

from src.database.connection import engine


st.set_page_config(
    page_title="Benchmark Analysis | StockScope",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(ttl=300)
def load_market_data():
    query = """
        SELECT
            s.symbol,
            p.trade_date,
            p.close_price
        FROM daily_stock_prices p
        JOIN stocks s ON p.stock_id = s.stock_id
        ORDER BY p.trade_date, s.symbol
    """

    with engine.connect() as connection:
        df = pd.read_sql(text(query), connection)

    df["trade_date"] = pd.to_datetime(df["trade_date"])
    return df


st.title("📈 Benchmark Analysis")
st.caption("Compare individual stock performance against the NIFTY 50 benchmark.")

try:
    data = load_market_data()
except Exception as e:
    st.error(f"Unable to load MySQL data: {e}")
    st.stop()


if data.empty:
    st.warning("No market data available.")
    st.stop()


# Sidebar filters
st.sidebar.title("Benchmark Controls")

available_stocks = ["RELIANCE", "TCS"]
selected_stocks = st.sidebar.multiselect(
    "Select stocks",
    available_stocks,
    default=available_stocks,
)

min_date = data["trade_date"].min().date()
max_date = data["trade_date"].max().date()

selected_dates = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if len(selected_dates) != 2:
    st.info("Please select both start and end dates.")
    st.stop()

start_date, end_date = selected_dates

if not selected_stocks:
    st.warning("Select at least one stock.")
    st.stop()


# Keep benchmark data even if it is not selected as a stock
filtered = data[
    (data["symbol"].isin(selected_stocks + ["NIFTY50"]))
    & (data["trade_date"].dt.date >= start_date)
    & (data["trade_date"].dt.date <= end_date)
].copy()


# Convert closing prices into daily returns
prices = filtered.pivot(
    index="trade_date",
    columns="symbol",
    values="close_price"
).sort_index()

required = selected_stocks + ["NIFTY50"]
prices = prices.dropna(subset=required)

if len(prices) < 3:
    st.warning("Not enough common trading dates for benchmark analysis.")
    st.stop()


returns = prices.pct_change().dropna()

if returns.empty:
    st.warning("Unable to calculate returns for this date range.")
    st.stop()


# Cumulative performance
cumulative_returns = (1 + returns).cumprod() - 1

performance_data = (
    cumulative_returns.reset_index()
    .melt(
        id_vars="trade_date",
        var_name="Instrument",
        value_name="Cumulative Return"
    )
)

st.subheader("Cumulative Return Comparison")

performance_chart = px.line(
    performance_data,
    x="trade_date",
    y="Cumulative Return",
    color="Instrument",
    title="Stock Performance vs NIFTY 50",
)

performance_chart.update_yaxes(tickformat=".1%")
st.plotly_chart(performance_chart, use_container_width=True)


# Growth of INR 10,000
growth = (1 + returns).cumprod() * 10000

growth_data = (
    growth.reset_index()
    .melt(
        id_vars="trade_date",
        var_name="Instrument",
        value_name="Investment Value"
    )
)

st.subheader("Growth of INR 10,000")

growth_chart = px.line(
    growth_data,
    x="trade_date",
    y="Investment Value",
    color="Instrument",
    title="Hypothetical Investment Growth"
)

growth_chart.update_yaxes(tickprefix="INR ")
st.plotly_chart(growth_chart, use_container_width=True)


# Benchmark comparison metrics
st.subheader("Benchmark Performance Summary")

benchmark_return = cumulative_returns["NIFTY50"].iloc[-1]

summary = []

for symbol in selected_stocks:
    stock_return = cumulative_returns[symbol].iloc[-1]

    correlation = returns[symbol].corr(returns["NIFTY50"])

    benchmark_variance = returns["NIFTY50"].var()

    beta = (
        returns[symbol].cov(returns["NIFTY50"]) / benchmark_variance
        if benchmark_variance != 0 else np.nan
    )

    excess_return = stock_return - benchmark_return

    summary.append({
        "Stock": symbol,
        "Stock Return (%)": stock_return * 100,
        "NIFTY 50 Return (%)": benchmark_return * 100,
        "Excess Return (pp)": excess_return * 100,
        "Beta": beta,
        "Correlation": correlation,
        "Outperformed Benchmark": (
            "Yes" if stock_return > benchmark_return else "No"
        )
    })


summary_df = pd.DataFrame(summary)

display_df = summary_df.copy()
numeric_columns = display_df.select_dtypes(include="number").columns
display_df[numeric_columns] = display_df[numeric_columns].round(3)

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)


# Excess return chart
st.subheader("Excess Return Over NIFTY 50")

excess_chart = px.bar(
    summary_df,
    x="Stock",
    y="Excess Return (pp)",
    color="Stock",
    title="Stock Return Minus NIFTY 50 Return",
    text_auto=".2f"
)

st.plotly_chart(excess_chart, use_container_width=True)


# Correlation chart
st.subheader("Correlation with NIFTY 50")

correlation_df = summary_df[["Stock", "Correlation"]]

correlation_chart = px.bar(
    correlation_df,
    x="Stock",
    y="Correlation",
    color="Stock",
    title="Daily Return Correlation with NIFTY 50",
    text_auto=".3f"
)

correlation_chart.update_yaxes(range=[-1, 1])
st.plotly_chart(correlation_chart, use_container_width=True)


# Methodology
with st.expander("Understand Benchmark Analysis"):

    st.markdown("""
    - **Cumulative Return:** Total percentage change in investment value over the selected period.
    - **Excess Return:** Stock cumulative return minus NIFTY 50 cumulative return, expressed in percentage points.
    - **Beta:** Measures how sensitive a stock's daily returns are to NIFTY 50 daily returns.
    - **Correlation:** Measures the strength and direction of the relationship between stock and benchmark daily returns.

    **Methodology:** Adjusted closing prices are retrieved from MySQL. Only common trading dates are used for comparison.

    The hypothetical INR 10,000 investment excludes taxes and transaction costs. Historical performance does not guarantee future results.
    """)
