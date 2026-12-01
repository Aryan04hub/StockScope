
import pandas as pd
from sqlalchemy import text

from src.database.connection import engine


def export_tableau_data():

    query = """
        SELECT
            s.symbol,
            s.company_name,
            s.instrument_type,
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
        df = pd.read_sql(text(query), connection)

    output_path = "data/processed/tableau_market_data.csv"

    df.to_csv(output_path, index=False)

    print("Tableau data export successful!")
    print(f"File: {output_path}")
    print(f"Total records: {len(df)}")
    print("\nRecords by instrument:")
    print(df.groupby("symbol").size())


if __name__ == "__main__":
    export_tableau_data()
