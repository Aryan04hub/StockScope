
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sqlalchemy import text

from src.database.connection import engine


st.set_page_config(
    page_title="Risk Analytics | StockScope",
    page_icon="⚠️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# -------------------------------
# Load data from MySQL
# -------------------------------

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


st.title("⚠️ Risk Analytics")
st.caption("Understand volatility, downside risk and risk-adjusted performance.")

try:
    data = load_market_data()
except Exception as e:
    st.error(f"Unable to load data from MySQL: {e}")
    st.stop()


if data.empty:
    st.warning("No market data is available.")
    st.stop()


# -------------------------------
# Sidebar filters
# -------------------------------

st.sidebar.title("Risk Analytics Controls")

symbols = sorted(data["symbol"].unique())

selected_symbols = st.sidebar.multiselect(
    "Select instruments",
    symbols,
    default=symbols,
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
    st.info("Please select both a start date and an end date.")
    st.stop()

start_date, end_date = selected_dates

filtered = data[
    (data["symbol"].isin(selected_symbols))
    & (data["trade_date"].dt.date >= start_date)
    & (data["trade_date"].dt.date <= end_date)
].copy()

if filtered.empty:
    st.warning("No data found for the selected filters.")
    st.stop()


# -------------------------------
# Calculate daily returns
# -------------------------------

filtered = filtered.sort_values(["symbol", "trade_date"])

filtered["daily_return"] = (
    filtered.groupby("symbol")["close_price"].pct_change()
)

returns = filtered.dropna(subset=["daily_return"]).copy()

if returns.empty:
    st.warning("Not enough price observations to calculate risk.")
    st.stop()


# -------------------------------
# Risk metrics
# -------------------------------

RISK_FREE_RATE = 0.06
TRADING_DAYS = 252

risk_rows = []

for symbol in selected_symbols:

    stock_returns = returns.loc[
        returns["symbol"] == symbol, "daily_return"
    ].dropna()

    if len(stock_returns) < 2:
        continue

    daily_mean = stock_returns.mean()
    daily_std = stock_returns.std()

    annual_return = daily_mean * TRADING_DAYS
    annual_volatility = daily_std * np.sqrt(TRADING_DAYS)

    sharpe_ratio = (
        (annual_return - RISK_FREE_RATE) / annual_volatility
        if annual_volatility != 0 else np.nan
    )

    wealth = (1 + stock_returns).cumprod()
    drawdown = wealth / wealth.cummax() - 1
    max_drawdown = drawdown.min()

    var_threshold = stock_returns.quantile(0.05)
    historical_var = -var_threshold

    tail_returns = stock_returns[stock_returns <= var_threshold]
    cvar = -tail_returns.mean() if not tail_returns.empty else np.nan

    risk_rows.append({
        "Instrument": symbol,
        "Trading Days": len(stock_returns),
        "Annualized Return (%)": annual_return * 100,
        "Annualized Volatility (%)": annual_volatility * 100,
        "Sharpe Ratio": sharpe_ratio,
        "Maximum Drawdown (%)": max_drawdown * 100,
        "Daily VaR 95 (%)": historical_var * 100,
        "Daily CVaR 95 (%)": cvar * 100,
        "Best Daily Return (%)": stock_returns.max() * 100,
        "Worst Daily Return (%)": stock_returns.min() * 100,
    })


risk_df = pd.DataFrame(risk_rows)

if risk_df.empty:
    st.warning("Insufficient data to calculate the selected risk metrics.")
    st.stop()


# -------------------------------
# KPI section
# -------------------------------

st.subheader("Risk Summary")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Instruments Analysed",
        len(risk_df)
    )

with col2:
    st.metric(
        "Average Volatility",
        f"{risk_df['Annualized Volatility (%)'].mean():.2f}%"
    )

with col3:
    st.metric(
        "Average Sharpe Ratio",
        f"{risk_df['Sharpe Ratio'].mean():.3f}"
    )

with col4:
    st.metric(
        "Worst Maximum Drawdown",
        f"{risk_df['Maximum Drawdown (%)'].min():.2f}%"
    )


st.divider()


# -------------------------------
# Risk comparison table
# -------------------------------

st.subheader("Instrument-wise Risk Metrics")

display_df = risk_df.copy()

numeric_columns = display_df.select_dtypes(include="number").columns
display_df[numeric_columns] = display_df[numeric_columns].round(3)

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)


st.divider()


# -------------------------------
# Volatility comparison
# -------------------------------

st.subheader("Annualized Volatility Comparison")

vol_chart = px.bar(
    risk_df,
    x="Instrument",
    y="Annualized Volatility (%)",
    color="Instrument",
    title="Annualized Historical Volatility",
    text_auto=".2f",
)

st.plotly_chart(vol_chart, use_container_width=True)


# -------------------------------
# Maximum drawdown comparison
# -------------------------------

st.subheader("Maximum Drawdown Comparison")

drawdown_chart = px.bar(
    risk_df,
    x="Instrument",
    y="Maximum Drawdown (%)",
    color="Instrument",
    title="Maximum Historical Drawdown",
    text_auto=".2f",
)

st.plotly_chart(drawdown_chart, use_container_width=True)


# -------------------------------
# Sharpe ratio comparison
# -------------------------------

st.subheader("Risk-Adjusted Performance")

sharpe_chart = px.bar(
    risk_df,
    x="Instrument",
    y="Sharpe Ratio",
    color="Instrument",
    title="Sharpe Ratio Comparison",
    text_auto=".3f",
)

st.plotly_chart(sharpe_chart, use_container_width=True)


# -------------------------------
# Historical daily returns
# -------------------------------

st.subheader("Daily Return Distribution")

return_chart = px.box(
    returns,
    x="symbol",
    y="daily_return",
    color="symbol",
    title="Distribution of Daily Returns",
)

return_chart.update_yaxes(tickformat=".1%")

st.plotly_chart(return_chart, use_container_width=True)


# -------------------------------
# Methodology
# -------------------------------

with st.expander("Understand the Risk Metrics"):

    st.markdown("""
    - **Annualized Volatility:** Measures how much returns fluctuate.
    - **Sharpe Ratio:** Measures excess annualized return per unit of annualized risk. This project assumes a 6% annual risk-free rate.
    - **Maximum Drawdown:** Largest historical percentage fall from a previous portfolio-value peak.
    - **VaR 95%:** Historical estimate of the daily loss threshold at the 95% confidence level.
    - **CVaR 95%:** Average loss on days when returns fall beyond the historical VaR threshold.

    **Methodology:** Daily returns are calculated from adjusted closing prices stored in MySQL. Annualization uses 252 trading days. VaR and CVaR use historical daily returns.

    These are historical risk estimates, not predictions or guarantees of future performance.
    """)
