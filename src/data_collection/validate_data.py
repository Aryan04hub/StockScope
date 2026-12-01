
"""
StockScope - Market Data Validation

Audits downloaded market data without modifying the original CSV files.
"""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATASETS = {
    "RELIANCE": "reliance_5y.csv",
    "TCS": "tcs_5y.csv",
    "NIFTY50": "nifty50_5y.csv",
}

REQUIRED_COLUMNS = [
    "Date",
    "Close",
    "High",
    "Low",
    "Open",
    "Volume",
]

PRICE_COLUMNS = ["Open", "High", "Low", "Close"]


def validate_dataset(name: str, filename: str) -> dict:
    """Validate one market dataset and return an audit report."""

    file_path = RAW_DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    df = pd.read_csv(file_path)

    print("\n" + "=" * 65)
    print(f"DATA VALIDATION: {name}")
    print("=" * 65)

    # 1. Basic structure
    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    print(f"Rows: {len(df)}")
    print(f"Columns: {df.columns.tolist()}")
    print(f"Missing required columns: {missing_columns}")

    if missing_columns:
        print("VALIDATION STATUS: FAILED")
        return {
            "instrument": name,
            "rows": len(df),
            "status": "FAILED - Missing columns",
        }

    # 2. Convert date and numeric columns
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    for column in PRICE_COLUMNS + ["Volume"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # 3. Missing values
    missing_values = df[REQUIRED_COLUMNS].isna().sum()

    print("\nMissing values:")
    print(missing_values.to_string())

    # 4. Duplicate records and dates
    duplicate_records = df.duplicated().sum()
    duplicate_dates = df["Date"].duplicated().sum()

    print(f"\nDuplicate records: {duplicate_records}")
    print(f"Duplicate dates: {duplicate_dates}")

    # 5. Date validation
    invalid_dates = df["Date"].isna().sum()
    valid_dates = df["Date"].dropna()

    dates_sorted = valid_dates.is_monotonic_increasing

    if not valid_dates.empty:
        print(f"Date range: {valid_dates.min().date()} to {valid_dates.max().date()}")
    else:
        print("Date range: unavailable")

    print(f"Invalid dates: {invalid_dates}")
    print(f"Dates in chronological order: {dates_sorted}")

    # 6. Price validation
    invalid_prices = (df[PRICE_COLUMNS] <= 0).any(axis=1).sum()

    # Check OHLC relationships only where all four prices exist
    complete_prices = df[PRICE_COLUMNS].notna().all(axis=1)

    invalid_high = (
        df["High"] < df[["Open", "Close", "Low"]].max(axis=1)
    ) & complete_prices

    invalid_low = (
        df["Low"] > df[["Open", "Close", "High"]].min(axis=1)
    ) & complete_prices

    invalid_ohlc = (invalid_high | invalid_low).sum()

    print(f"\nRows with non-positive prices: {invalid_prices}")
    print(f"Rows with invalid OHLC relationships: {invalid_ohlc}")

    # 7. Volume validation
    negative_volume = (df["Volume"] < 0).sum()

    print(f"Rows with negative volume: {negative_volume}")

    # 8. Data types
    print("\nData types:")
    print(df[REQUIRED_COLUMNS].dtypes.to_string())

    # 9. Overall validation status
    has_issues = any([
        missing_values.sum() > 0,
        duplicate_records > 0,
        duplicate_dates > 0,
        invalid_dates > 0,
        not dates_sorted,
        invalid_prices > 0,
        invalid_ohlc > 0,
        negative_volume > 0,
    ])

    status = "REVIEW REQUIRED" if has_issues else "PASSED"

    print("\n" + "-" * 65)
    print(f"VALIDATION STATUS: {status}")
    print("-" * 65)

    return {
        "instrument": name,
        "rows": len(df),
        "duplicate_dates": int(duplicate_dates),
        "missing_values": int(missing_values.sum()),
        "invalid_prices": int(invalid_prices),
        "invalid_ohlc": int(invalid_ohlc),
        "negative_volume": int(negative_volume),
        "status": status,
    }


def main():
    """Validate every configured dataset."""

    reports = []

    for name, filename in DATASETS.items():
        report = validate_dataset(name, filename)
        reports.append(report)

    print("\n\n" + "=" * 75)
    print("STOCKSCOPE - FINAL DATA QUALITY SUMMARY")
    print("=" * 75)

    summary = pd.DataFrame(reports)
    print(summary.to_string(index=False))

    print("\nValidation completed. Original raw files were not modified.")


if __name__ == "__main__":
    main()
