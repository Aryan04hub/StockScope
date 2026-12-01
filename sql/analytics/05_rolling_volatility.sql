
-- StockScope: 30-Day and 90-Day Rolling Volatility

WITH daily_returns AS (
    SELECT
        p.stock_id,
        s.symbol,
        p.trade_date,

        (
            (p.close_price /
             LAG(p.close_price) OVER (
                 PARTITION BY p.stock_id
                 ORDER BY p.trade_date
             )) - 1
        ) AS daily_return

    FROM daily_stock_prices p
    JOIN stocks s
        ON p.stock_id = s.stock_id
),

rolling_metrics AS (
    SELECT
        symbol,
        trade_date,
        daily_return,

        STDDEV_SAMP(daily_return) OVER (
            PARTITION BY symbol
            ORDER BY trade_date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) * SQRT(252) * 100 AS volatility_30d_pct,

        STDDEV_SAMP(daily_return) OVER (
            PARTITION BY symbol
            ORDER BY trade_date
            ROWS BETWEEN 89 PRECEDING AND CURRENT ROW
        ) * SQRT(252) * 100 AS volatility_90d_pct

    FROM daily_returns
)

SELECT
    symbol,
    trade_date,
    ROUND(daily_return * 100, 4) AS daily_return_pct,
    ROUND(volatility_30d_pct, 4) AS volatility_30d_pct,
    ROUND(volatility_90d_pct, 4) AS volatility_90d_pct

FROM rolling_metrics

WHERE daily_return IS NOT NULL

ORDER BY symbol, trade_date;
