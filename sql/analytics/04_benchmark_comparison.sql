
-- StockScope: Monthly Stock vs NIFTY50 Benchmark Comparison

WITH ranked_monthly_prices AS (
    SELECT
        p.stock_id,
        s.symbol,
        p.trade_date,
        p.close_price,
        YEAR(p.trade_date) AS year,
        MONTH(p.trade_date) AS month,

        ROW_NUMBER() OVER (
            PARTITION BY
                p.stock_id,
                YEAR(p.trade_date),
                MONTH(p.trade_date)
            ORDER BY p.trade_date DESC
        ) AS month_rank

    FROM daily_stock_prices p
    JOIN stocks s
        ON p.stock_id = s.stock_id
),

monthly_closes AS (
    SELECT
        stock_id,
        symbol,
        year,
        month,
        trade_date AS month_end_date,
        close_price AS month_end_close

    FROM ranked_monthly_prices
    WHERE month_rank = 1
),

monthly_returns AS (
    SELECT
        stock_id,
        symbol,
        year,
        month,
        month_end_date,

        ROUND(
            (
                (month_end_close -
                 LAG(month_end_close) OVER (
                     PARTITION BY stock_id
                     ORDER BY year, month
                 ))
                /
                LAG(month_end_close) OVER (
                    PARTITION BY stock_id
                    ORDER BY year, month
                )
            ) * 100,
            4
        ) AS monthly_return_pct

    FROM monthly_closes
),

benchmark_comparison AS (
    SELECT
        stock.symbol,
        stock.year,
        stock.month,
        stock.month_end_date,

        stock.monthly_return_pct AS stock_return_pct,

        benchmark.monthly_return_pct AS nifty50_return_pct,

        ROUND(
            stock.monthly_return_pct -
            benchmark.monthly_return_pct,
            4
        ) AS excess_return_pct

    FROM monthly_returns stock

    JOIN monthly_returns benchmark
        ON stock.year = benchmark.year
        AND stock.month = benchmark.month

    WHERE stock.symbol IN ('RELIANCE', 'TCS')
      AND benchmark.symbol = 'NIFTY50'
)

SELECT
    symbol,
    year,
    month,
    month_end_date,
    stock_return_pct,
    nifty50_return_pct,
    excess_return_pct,

    CASE
        WHEN excess_return_pct > 0 THEN 'Outperformed'
        WHEN excess_return_pct < 0 THEN 'Underperformed'
        ELSE 'Matched Benchmark'
    END AS performance_status

FROM benchmark_comparison

WHERE stock_return_pct IS NOT NULL
  AND nifty50_return_pct IS NOT NULL

ORDER BY symbol, year, month;
