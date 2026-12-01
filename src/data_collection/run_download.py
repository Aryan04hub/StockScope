
"""
StockScope - Historical Market Data Download

Downloads historical data and saves it as CSV files.
"""

from pathlib import Path

from src.data_collection.market_data import (
    download_all_market_data,
)


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Raw data storage directory
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


def main():

    # Create directory if it does not exist
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Download all configured instruments
    datasets = download_all_market_data(period="5y")

    print("\n" + "=" * 60)
    print("STOCKSCOPE DATA STORAGE")
    print("=" * 60)

    for name, data in datasets.items():

        # Generate filename
        filename = f"{name.lower()}_5y.csv"

        # Complete file path
        file_path = RAW_DATA_DIR / filename

        # Save dataset
        data.to_csv(file_path, index=True)

        print(f"\nInstrument: {name}")
        print(f"Records: {len(data)}")
        print(f"Saved to: {file_path}")

    print("\nAll datasets saved successfully!")


if __name__ == "__main__":
    main()
