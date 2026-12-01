
-- StockScope: Annual Stock Returns

WITH ranked_yearly_prices AS (
    SELECT
        p.stock_id,
        s.symbol,
        p.trade_date,
        p.close_price,

        ROW_NUMBER() OVER (
            PARTITION BY p.stock_id, YEAR(p.trade_date)
            ORDER BY p.trade_date DESC
        ) AS year_rank

    FROM daily_stock_prices p
    JOIN stocks s
        ON p.stock_id = s.stock_id
),

yearly_closes AS (
    SELECT
        stock_id,
        symbol,
        trade_date AS year_end_date,
        YEAR(trade_date) AS year,
        close_price AS year_end_close

    FROM ranked_yearly_prices
    WHERE year_rank = 1
),

annual_returns AS (
    SELECT
        symbol,
        year,
        year_end_date,
        year_end_close,

        LAG(year_end_close) OVER (
            PARTITION BY stock_id
            ORDER BY year
        ) AS previous_year_close

    FROM yearly_closes
)

SELECT
    symbol,
    year,
    year_end_date,
    year_end_close,
    previous_year_close,

    ROUND(
        (
            (year_end_close - previous_year_close)
            / previous_year_close
        ) * 100,
        4
    ) AS annual_return_pct

FROM annual_returns
WHERE previous_year_close IS NOT NULL
ORDER BY symbol, year;
