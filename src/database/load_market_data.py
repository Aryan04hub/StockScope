
"""
StockScope - Market Data ETL Pipeline

Loads validated historical market data from CSV files
into the MySQL database.
"""

from pathlib import Path

import pandas as pd
from sqlalchemy import MetaData, Table
from sqlalchemy.dialects.mysql import insert

from src.database.connection import engine


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


# Map instrument names to database IDs
STOCK_IDS = {
    "RELIANCE": 1,
    "TCS": 2,
    "NIFTY50": 3,
}


def load_csv(instrument: str) -> pd.DataFrame:
    """Read and prepare an instrument's historical CSV."""

    file_path = RAW_DATA_DIR / f"{instrument.lower()}_5y.csv"

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path}"
        )

    df = pd.read_csv(file_path, parse_dates=["Date"])

    required_columns = [
        "Date", "Open", "High", "Low", "Close", "Volume"
    ]

    missing = set(required_columns) - set(df.columns)

    if missing:
        raise ValueError(
            f"{instrument}: Missing columns {missing}"
        )

    if df[required_columns].isnull().any().any():
        raise ValueError(
            f"{instrument}: Missing values found"
        )

    df = df[required_columns].copy()

    # Convert to database-compatible values
    df["Date"] = df["Date"].dt.date

    for column in ["Open", "High", "Low", "Close"]:
        df[column] = df[column].astype(float)

    df["Volume"] = df["Volume"].astype("int64")

    if (df[["Open", "High", "Low", "Close"]] <= 0).any().any():
        raise ValueError(
            f"{instrument}: Non-positive price detected"
        )

    if (df["Volume"] < 0).any():
        raise ValueError(
            f"{instrument}: Negative volume detected"
        )

    if df["Date"].duplicated().any():
        raise ValueError(
            f"{instrument}: Duplicate trading dates detected"
        )

    if (
        (df["High"] < df[["Open", "Low", "Close"]].max(axis=1))
        | (df["Low"] > df[["Open", "Close"]].min(axis=1))
    ).any():
        raise ValueError(
            f"{instrument}: Invalid OHLC relationships"
        )

    return df


def load_instrument_data(
    instrument: str,
    stock_id: int,
) -> int:
    """Insert or update one instrument's market data."""

    df = load_csv(instrument)

    records = []

    for row in df.itertuples(index=False):
        records.append({
            "stock_id": stock_id,
            "trade_date": row.Date,
            "open_price": row.Open,
            "high_price": row.High,
            "low_price": row.Low,
            "close_price": row.Close,
            "volume": row.Volume,
            "data_source": "Yahoo Finance",
        })

    if not records:
        return 0

    metadata = MetaData()

    prices_table = Table(
        "daily_stock_prices",
        metadata,
        autoload_with=engine,
    )

    insert_statement = insert(prices_table).values(records)

    upsert_statement = insert_statement.on_duplicate_key_update(
        open_price=insert_statement.inserted.open_price,
        high_price=insert_statement.inserted.high_price,
        low_price=insert_statement.inserted.low_price,
        close_price=insert_statement.inserted.close_price,
        volume=insert_statement.inserted.volume,
        data_source=insert_statement.inserted.data_source,
    )

    with engine.begin() as connection:
        connection.execute(upsert_statement)

    return len(records)


def main():
    """Load all configured instruments into MySQL."""

    print("=" * 60)
    print("STOCKSCOPE - MARKET DATA ETL")
    print("=" * 60)

    total_records = 0

    for instrument, stock_id in STOCK_IDS.items():

        print(f"\nProcessing {instrument}...")

        count = load_instrument_data(
            instrument,
            stock_id,
        )

        total_records += count

        print(f"Successfully processed {count} records.")

    print("\n" + "=" * 60)
    print(f"TOTAL RECORDS PROCESSED: {total_records}")
    print("=" * 60)


if __name__ == "__main__":
    main()
