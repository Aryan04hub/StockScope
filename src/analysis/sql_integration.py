
"""StockScope: SQL analytics integration with Python."""

import pandas as pd
from sqlalchemy import text
from pathlib import Path
from src.database.connection import engine


def get_risk_summary():
    """Fetch consolidated risk and performance metrics from MySQL."""

    query = text("""
        SELECT
            s.symbol,
            COUNT(*) AS trading_days,
            MIN(p.trade_date) AS analysis_start_date,
            MAX(p.trade_date) AS analysis_end_date,

            ROUND(AVG(d.daily_return) * 100, 4)
                AS avg_daily_return_pct,

            ROUND(AVG(d.daily_return) * 252 * 100, 4)
                AS annualized_avg_return_pct,

            ROUND(STDDEV_SAMP(d.daily_return) * SQRT(252) * 100, 4)
                AS annualized_volatility_pct,

            ROUND(MAX(d.daily_return) * 100, 4)
                AS best_daily_return_pct,

            ROUND(MIN(d.daily_return) * 100, 4)
                AS worst_daily_return_pct,

            ROUND(MIN(d.drawdown_pct), 4)
                AS maximum_drawdown_pct,

            ROUND(
                (AVG(d.daily_return) * 252 - 0.06) /
                (STDDEV_SAMP(d.daily_return) * SQRT(252)),
                4
            ) AS sharpe_ratio

        FROM (
            SELECT
                p.stock_id,
                p.trade_date,

                (p.close_price / LAG(p.close_price) OVER (
                    PARTITION BY p.stock_id
                    ORDER BY p.trade_date
                )) - 1 AS daily_return,

                ((p.close_price / MAX(p.close_price) OVER (
                    PARTITION BY p.stock_id
                    ORDER BY p.trade_date
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                )) - 1) * 100 AS drawdown_pct

            FROM daily_stock_prices p
        ) d

        JOIN daily_stock_prices p
            ON d.stock_id = p.stock_id
            AND d.trade_date = p.trade_date

        JOIN stocks s
            ON d.stock_id = s.stock_id

        WHERE d.daily_return IS NOT NULL

        GROUP BY s.symbol

        ORDER BY s.symbol;
    """)

    with engine.connect() as connection:
        result = pd.read_sql(query, connection)

    return result





# SQL analytics files and their corresponding CSV reports

SQL_REPORTS = {
    "01_daily_returns.sql": "sql_daily_returns.csv",
    "02_monthly_returns.sql": "sql_monthly_returns.csv",
    "03_annual_returns.sql": "sql_annual_returns.csv",
    "04_benchmark_comparison.sql": "sql_benchmark_comparison.csv",
    "05_rolling_volatility.sql": "sql_rolling_volatility.csv",
}


def export_sql_reports():
    """Execute SQL analytics files and export results to CSV."""

    project_root = Path(__file__).resolve().parents[2]
    sql_directory = project_root / "sql" / "analytics"
    reports_directory = project_root / "reports"

    reports_directory.mkdir(exist_ok=True)

    with engine.connect() as connection:

        for sql_file, csv_file in SQL_REPORTS.items():

            sql_path = sql_directory / sql_file
            output_path = reports_directory / csv_file

            print(f"\nProcessing: {sql_file}")

            # Read the existing SQL query
            sql_query = sql_path.read_text(encoding="utf-8")

            # Execute SQL and retrieve results in Pandas
            df = pd.read_sql(text(sql_query), connection)

            # Export results
            df.to_csv(output_path, index=False)

            print(f"Rows exported: {len(df)}")
            print(f"Saved: {output_path.relative_to(project_root)}")


    # Export the consolidated risk summary
    risk_summary = get_risk_summary()

    risk_output = reports_directory / "sql_risk_summary.csv"

    risk_summary.to_csv(risk_output, index=False)

    print("\nRisk summary exported.")
    print(f"Rows exported: {len(risk_summary)}")


    print("\n" + "=" * 60)
    print("ALL SQL ANALYTICS REPORTS EXPORTED SUCCESSFULLY")
    print("=" * 60)

if __name__ == "__main__":
    export_sql_reports()