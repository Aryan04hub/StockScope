
-- StockScope: Consolidated Risk and Performance Summary
-- Annual risk-free rate assumption: 6%
-- Annual trading days assumption: 252

WITH daily_prices AS (
    SELECT
        p.stock_id,
        s.symbol,
        p.trade_date,
        p.close_price,

        LAG(p.close_price) OVER (
            PARTITION BY p.stock_id
            ORDER BY p.trade_date
        ) AS previous_close,

        MAX(p.close_price) OVER (
            PARTITION BY p.stock_id
            ORDER BY p.trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS running_peak

    FROM daily_stock_prices p
    JOIN stocks s
        ON p.stock_id = s.stock_id
),

daily_metrics AS (
    SELECT
        stock_id,
        symbol,
        trade_date,

        (close_price / previous_close) - 1
            AS daily_return,

        ((close_price / running_peak) - 1) * 100
            AS drawdown_pct

    FROM daily_prices
    WHERE previous_close IS NOT NULL
),

summary AS (
    SELECT
        symbol,
        COUNT(*) AS trading_days,
        MIN(trade_date) AS analysis_start_date,
        MAX(trade_date) AS analysis_end_date,

        AVG(daily_return) AS avg_daily_return,
        STDDEV_SAMP(daily_return) AS daily_volatility,

        MAX(daily_return) AS best_daily_return,
        MIN(daily_return) AS worst_daily_return,

        MIN(drawdown_pct) AS maximum_drawdown

    FROM daily_metrics
    GROUP BY symbol
)

SELECT
    symbol,
    trading_days,
    analysis_start_date,
    analysis_end_date,

    ROUND(avg_daily_return * 100, 4)
        AS avg_daily_return_pct,

    ROUND(avg_daily_return * 252 * 100, 4)
        AS annualized_avg_return_pct,

    ROUND(daily_volatility * SQRT(252) * 100, 4)
        AS annualized_volatility_pct,

    ROUND(best_daily_return * 100, 4)
        AS best_daily_return_pct,

    ROUND(worst_daily_return * 100, 4)
        AS worst_daily_return_pct,

    ROUND(maximum_drawdown, 4)
        AS maximum_drawdown_pct,

    ROUND(
        (avg_daily_return * 252 - 0.06) /
        (daily_volatility * SQRT(252)),
        4
    ) AS sharpe_ratio

FROM summary
ORDER BY symbol;
