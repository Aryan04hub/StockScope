
"""
StockScope - Market Data Collection Engine

Downloads historical Indian stock market data using yfinance.
"""

from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf


# Instruments tracked by StockScope
TICKERS = {
    "RELIANCE": "RELIANCE.NS",
    "TCS": "TCS.NS",
    "NIFTY50": "^NSEI",
}


def download_market_data(
    ticker: str,
    period: str = "5y",
    interval: str = "1d",
) -> pd.DataFrame:
    """
    Download historical market data for a given ticker.

    Parameters
    ----------
    ticker : str
        Yahoo Finance ticker symbol.
    period : str
        Historical period, e.g. 1y, 2y, 5y.
    interval : str
        Data interval, e.g. 1d, 1wk, 1mo.

    Returns
    -------
    pd.DataFrame
        Historical OHLCV data with adjusted prices.
    """

    try:
        print(f"Downloading data for {ticker}...")

        data = yf.download(
            ticker,
            period=period,
            interval=interval,
            auto_adjust=True,
            progress=False,
            threads=False,
        )

        if data.empty:
            raise ValueError(f"No data returned for {ticker}")

        # Handle yfinance MultiIndex columns
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        data.index = pd.to_datetime(data.index)
        data.index.name = "Date"

        # Remove duplicate dates
        data = data[~data.index.duplicated(keep="first")]

        # Sort chronologically
        data = data.sort_index()

        print(f"Successfully downloaded {len(data)} rows for {ticker}")

        return data

    except Exception as error:
        raise RuntimeError(
            f"Failed to download {ticker}: {error}"
        ) from error


def download_all_market_data(
    period: str = "5y",
) -> dict[str, pd.DataFrame]:
    """
    Download historical data for all configured instruments.
    """

    market_data = {}

    for name, ticker in TICKERS.items():
        market_data[name] = download_market_data(
            ticker=ticker,
            period=period,
        )

    return market_data
