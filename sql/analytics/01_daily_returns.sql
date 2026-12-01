
-- StockScope: Daily Stock Returns
-- Calculate daily percentage returns using LAG().

WITH daily_prices AS (
    SELECT
        s.symbol,
        p.trade_date,
        p.close_price,

        LAG(p.close_price) OVER (
            PARTITION BY p.stock_id
            ORDER BY p.trade_date
        ) AS previous_close

    FROM daily_stock_prices p
    JOIN stocks s
        ON p.stock_id = s.stock_id
)

SELECT
    symbol,
    trade_date,
    close_price,
    previous_close,

    ROUND(
        ((close_price - previous_close)
        / previous_close) * 100,
        4
    ) AS daily_return_pct

FROM daily_prices
WHERE previous_close IS NOT NULL
ORDER BY symbol, trade_date;
