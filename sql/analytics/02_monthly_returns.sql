
-- StockScope: Monthly Stock Returns
-- Uses the final available trading-day close of each month.

WITH ranked_monthly_prices AS (
    SELECT
        p.stock_id,
        s.symbol,
        p.trade_date,
        p.close_price,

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
        trade_date AS month_end_date,
        YEAR(trade_date) AS year,
        MONTH(trade_date) AS month,
        close_price AS month_end_close

    FROM ranked_monthly_prices
    WHERE month_rank = 1
),

monthly_returns AS (
    SELECT
        symbol,
        month_end_date,
        year,
        month,
        month_end_close,

        LAG(month_end_close) OVER (
            PARTITION BY stock_id
            ORDER BY month_end_date
        ) AS previous_month_close

    FROM monthly_closes
)

SELECT
    symbol,
    year,
    month,
    month_end_date,
    month_end_close,
    previous_month_close,

    ROUND(
        (
            (month_end_close - previous_month_close)
            / previous_month_close
        ) * 100,
        4
    ) AS monthly_return_pct

FROM monthly_returns
WHERE previous_month_close IS NOT NULL
ORDER BY symbol, year, month;
