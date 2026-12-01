
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import text

from src.database.connection import engine


st.set_page_config(
    page_title="Correlation Analysis | StockScope",
    page_icon="🔗",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------
# Load data from MySQL
# --------------------------------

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


st.title("🔗 Correlation Analysis")
st.caption("Explore relationships between Indian stocks and the NIFTY 50 benchmark.")


try:
    data = load_market_data()
except Exception as e:
    st.error(f"Unable to load data from MySQL: {e}")
    st.stop()


if data.empty:
    st.warning("No market data available.")
    st.stop()


# --------------------------------
# Sidebar filters
# --------------------------------

st.sidebar.title("Correlation Controls")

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

if len(selected_symbols) < 2:
    st.warning("Select at least two instruments to calculate correlation.")
    st.stop()


# --------------------------------
# Prepare daily returns
# --------------------------------

filtered = data[
    (data["symbol"].isin(selected_symbols))
    & (data["trade_date"].dt.date >= start_date)
    & (data["trade_date"].dt.date <= end_date)
].copy()

prices = filtered.pivot(
    index="trade_date",
    columns="symbol",
    values="close_price"
).sort_index()

# Use common dates so all correlations use the same observations
prices = prices.dropna(how="any")

if len(prices) < 3:
    st.warning("Not enough common trading dates for correlation analysis.")
    st.stop()

returns = prices.pct_change().dropna()

if len(returns) < 2:
    st.warning("Not enough daily returns to calculate correlation.")
    st.stop()


# --------------------------------
# Correlation matrix
# --------------------------------

correlation_matrix = returns.corr()

st.subheader("Daily Return Correlation Matrix")

fig = px.imshow(
    correlation_matrix,
    text_auto=".3f",
    color_continuous_scale="RdBu_r",
    zmin=-1,
    zmax=1,
    aspect="auto",
    title="Pearson Correlation Between Instruments",
)

st.plotly_chart(fig, use_container_width=True)


# --------------------------------
# Pairwise correlation table
# --------------------------------

st.subheader("Pairwise Correlation")

pairwise_rows = []

for i, symbol1 in enumerate(correlation_matrix.columns):
    for symbol2 in correlation_matrix.columns[i + 1:]:
        value = correlation_matrix.loc[symbol1, symbol2]

        if value >= 0.7:
            interpretation = "Strong positive"
        elif value >= 0.3:
            interpretation = "Moderate positive"
        elif value > -0.3:
            interpretation = "Weak"
        elif value > -0.7:
            interpretation = "Moderate negative"
        else:
            interpretation = "Strong negative"

        pairwise_rows.append({
            "Instrument 1": symbol1,
            "Instrument 2": symbol2,
            "Correlation": value,
            "Interpretation": interpretation,
        })


pairwise_df = pd.DataFrame(pairwise_rows)

if not pairwise_df.empty:
    display_df = pairwise_df.copy()
    display_df["Correlation"] = display_df["Correlation"].round(3)

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
    )


# --------------------------------
# Rolling correlation
# --------------------------------

st.subheader("Rolling 90-Trading-Day Correlation")

rolling_window = st.slider(
    "Rolling window (trading days)",
    min_value=30,
    max_value=180,
    value=90,
    step=10,
)

benchmark_pairs = [
    symbol for symbol in selected_symbols
    if symbol != "NIFTY50"
]

if "NIFTY50" in selected_symbols and benchmark_pairs:

    rolling_data = pd.DataFrame(index=returns.index)

    for symbol in benchmark_pairs:
        rolling_data[symbol] = (
            returns[symbol]
            .rolling(rolling_window)
            .corr(returns["NIFTY50"])
        )

    rolling_long = (
        rolling_data.reset_index()
        .melt(
            id_vars="trade_date",
            var_name="Stock",
            value_name="Rolling Correlation",
        )
        .dropna()
    )

    if not rolling_long.empty:
        rolling_fig = px.line(
            rolling_long,
            x="trade_date",
            y="Rolling Correlation",
            color="Stock",
            title=f"{rolling_window}-Day Rolling Correlation with NIFTY 50",
        )

        rolling_fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="gray",
        )

        rolling_fig.update_yaxes(range=[-1, 1])

        st.plotly_chart(rolling_fig, use_container_width=True)
    else:
        st.info("Not enough observations for the selected rolling window.")

else:
    st.info("Select NIFTY50 and at least one stock to view rolling benchmark correlation.")


# --------------------------------
# Return scatter plot
# --------------------------------

st.subheader("Daily Return Relationship")

if len(selected_symbols) >= 2:

    stock1 = st.selectbox(
        "First instrument",
        selected_symbols,
        index=0,
    )

    stock2 = st.selectbox(
        "Second instrument",
        selected_symbols,
        index=1,
    )

    scatter_data = returns[[stock1, stock2]].reset_index()

    scatter_fig = px.scatter(
        scatter_data,
        x=stock1,
        y=stock2,
        trendline="ols",
        title=f"{stock1} vs {stock2} Daily Returns",
        labels={
            stock1: f"{stock1} Daily Return",
            stock2: f"{stock2} Daily Return",
        },
    )

    scatter_fig.update_xaxes(tickformat=".1%")
    scatter_fig.update_yaxes(tickformat=".1%")

    st.plotly_chart(scatter_fig, use_container_width=True)

    correlation_value = returns[stock1].corr(returns[stock2])

    st.metric(
        f"{stock1} / {stock2} Correlation",
        f"{correlation_value:.3f}",
    )


# --------------------------------
# Methodology
# --------------------------------

with st.expander("Understand Correlation Analysis"):

    st.markdown("""
    - **Correlation +1:** Two instruments tend to move in the same direction.
    - **Correlation 0:** No strong linear relationship is observed.
    - **Correlation -1:** Two instruments tend to move in opposite directions.
    - **Rolling Correlation:** Shows how the relationship changes over time.
    - **Diversification:** Combining assets with lower correlation may help reduce portfolio risk.

    **Methodology:** Pearson correlation is calculated using daily percentage returns from adjusted closing prices stored in MySQL. Only common trading dates are used.

    Correlation does not establish causation or guarantee diversification benefits.
    """)
