
import streamlit as st
import pandas as pd
import plotly.express as px

from sqlalchemy import text
from src.database.connection import engine


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="StockScope | Indian Equity Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }

        div[data-testid="stMetric"] {
            background-color: rgba(128, 128, 128, 0.08);
            border: 1px solid rgba(128, 128, 128, 0.2);
            padding: 16px;
            border-radius: 10px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# DATABASE FUNCTIONS
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_stocks():
    query = """
        SELECT stock_id, symbol, company_name, instrument_type
        FROM stocks
        ORDER BY stock_id
    """

    with engine.connect() as connection:
        return pd.read_sql(text(query), connection)


@st.cache_data(ttl=300)
def load_market_data():
    query = """
        SELECT
            s.symbol,
            s.company_name,
            p.trade_date,
            p.open_price,
            p.high_price,
            p.low_price,
            p.close_price,
            p.volume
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


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

st.title("📈 StockScope")
st.caption(
    "Indian Equity Market Analytics & Comparative Performance Intelligence"
)

try:
    stocks = load_stocks()
    market_data = load_market_data()

except Exception as error:
    st.error("Unable to connect to the StockScope database.")
    st.exception(error)
    st.stop()


if market_data.empty:
    st.warning("No market data is available in the database.")
    st.stop()


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.title("StockScope Controls")

available_symbols = market_data["symbol"].unique().tolist()

selected_symbols = st.sidebar.multiselect(
    "Select instruments",
    options=available_symbols,
    default=available_symbols,
)

min_date = market_data["trade_date"].min().date()
max_date = market_data["trade_date"].max().date()

selected_dates = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if not selected_symbols:
    st.warning("Please select at least one instrument.")
    st.stop()

if not isinstance(selected_dates, (tuple, list)) or len(selected_dates) != 2:
    st.info("Please select both a start date and an end date.")
    st.stop()

start_date, end_date = selected_dates

if start_date > end_date:
    st.error("Start date cannot be after end date.")
    st.stop()


filtered_data = market_data[
    (market_data["symbol"].isin(selected_symbols))
    & (market_data["trade_date"].dt.date >= start_date)
    & (market_data["trade_date"].dt.date <= end_date)
].copy()


if filtered_data.empty:
    st.warning("No records found for the selected filters.")
    st.stop()


# --------------------------------------------------
# TOP-LEVEL MARKET METRICS
# --------------------------------------------------

st.subheader("Market Overview")

latest_data = (
    filtered_data.sort_values("trade_date")
    .groupby("symbol")
    .tail(1)
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Instruments",
    len(selected_symbols),
)

col2.metric(
    "Total Records",
    f"{len(filtered_data):,}",
)

col3.metric(
    "Latest Trading Date",
    filtered_data["trade_date"].max().strftime("%d %b %Y"),
)

col4.metric(
    "Database Status",
    "Connected",
)


# --------------------------------------------------
# LATEST STOCK PRICES
# --------------------------------------------------

st.subheader("Latest Available Prices")

price_table = latest_data[
    ["symbol", "trade_date", "close_price", "volume"]
].copy()

price_table["trade_date"] = (
    price_table["trade_date"].dt.strftime("%d %b %Y")
)

price_table["close_price"] = price_table["close_price"].round(2)

price_table = price_table.rename(
    columns={
        "symbol": "Instrument",
        "trade_date": "Date",
        "close_price": "Closing Price",
        "volume": "Volume",
    }
)

st.dataframe(
    price_table,
    use_container_width=True,
    hide_index=True,
)


# --------------------------------------------------
# PRICE TREND
# --------------------------------------------------

st.subheader("Historical Price Comparison")

price_chart = px.line(
    filtered_data,
    x="trade_date",
    y="close_price",
    color="symbol",
    title="Historical Closing Prices",
    labels={
        "trade_date": "Trading Date",
        "close_price": "Closing Price",
        "symbol": "Instrument",
    },
)

price_chart.update_layout(
    hovermode="x unified",
    legend_title="Instrument",
)

st.plotly_chart(
    price_chart,
    use_container_width=True,
)


# --------------------------------------------------
# VOLUME ANALYSIS
# --------------------------------------------------

st.subheader("Trading Volume Analysis")

volume_chart = px.line(
    filtered_data,
    x="trade_date",
    y="volume",
    color="symbol",
    title="Historical Trading Volume",
    labels={
        "trade_date": "Trading Date",
        "volume": "Volume",
        "symbol": "Instrument",
    },
)

st.plotly_chart(
    volume_chart,
    use_container_width=True,
)


# --------------------------------------------------
# RAW MARKET DATA
# --------------------------------------------------

with st.expander("Explore Historical Market Data"):
    st.dataframe(
        filtered_data.sort_values(
            ["trade_date", "symbol"],
            ascending=[False, True],
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        label="Download Filtered Data as CSV",
        data=filtered_data.to_csv(index=False).encode("utf-8"),
        file_name="stockscope_filtered_market_data.csv",
        mime="text/csv",
    )


st.divider()

st.caption(
    "StockScope | Historical market analytics | "
    "Data source: Yahoo Finance | "
    "Not investment advice."
)
