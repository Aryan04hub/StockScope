
"""
StockScope - Advanced Financial Analytics

Calculates risk-adjusted returns, benchmark sensitivity,
rolling volatility, and periodic performance.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_DIR = PROJECT_ROOT / "reports"
VISUALIZATION_DIR = PROJECT_ROOT / "visualizations"

DATASETS = {
    "RELIANCE": "reliance_5y.csv",
    "TCS": "tcs_5y.csv",
    "NIFTY50": "nifty50_5y.csv",
}

TRADING_DAYS = 252
RISK_FREE_RATE = 0.06  # Assumed annual risk-free rate: 6%


def load_market_data():
    """Load historical market datasets."""

    datasets = {}

    for name, filename in DATASETS.items():

        df = pd.read_csv(RAW_DATA_DIR / filename)

        df["Date"] = pd.to_datetime(df["Date"])

        df = (
            df.set_index("Date")
            .sort_index()
        )

        datasets[name] = df

    return datasets


def calculate_advanced_metrics(datasets):
    """Calculate advanced risk and return metrics."""

    # Align daily returns using common trading dates
    returns = pd.DataFrame({
        name: df["Close"].pct_change(fill_method=None)
        for name, df in datasets.items()
    }).dropna()

    benchmark = returns["NIFTY50"]

    daily_rf = (1 + RISK_FREE_RATE) ** (
        1 / TRADING_DAYS
    ) - 1

    results = []

    for stock in ["RELIANCE", "TCS"]:

        stock_returns = returns[stock]

        # Annualized Sharpe Ratio
        excess_daily_returns = stock_returns - daily_rf

        sharpe_ratio = (
            excess_daily_returns.mean()
            / stock_returns.std()
        ) * np.sqrt(TRADING_DAYS)

        # Beta against NIFTY 50
        beta = (
            stock_returns.cov(benchmark)
            / benchmark.var()
        )

        # Annualized Jensen's Alpha
        stock_excess_return = (
            stock_returns.mean() * TRADING_DAYS
            - RISK_FREE_RATE
        )

        benchmark_excess_return = (
            benchmark.mean() * TRADING_DAYS
            - RISK_FREE_RATE
        )

        alpha = (
            stock_excess_return
            - beta * benchmark_excess_return
        ) * 100

        # Annualized arithmetic return
        annualized_return = (
            stock_returns.mean() * TRADING_DAYS
        ) * 100

        # Benchmark comparison
        stock_total_return = (
            (1 + stock_returns).prod() - 1
        ) * 100

        benchmark_total_return = (
            (1 + benchmark).prod() - 1
        ) * 100

        excess_total_return = (
            stock_total_return - benchmark_total_return
        )

        correlation = stock_returns.corr(benchmark)

        results.append({
            "Stock": stock,
            "Sharpe Ratio": sharpe_ratio,
            "Beta": beta,
            "Jensen Alpha (%)": alpha,
            "Annualized Arithmetic Return (%)": annualized_return,
            "Stock Total Return (%)": stock_total_return,
            "Benchmark Total Return (%)": benchmark_total_return,
            "Excess Total Return (pp)": excess_total_return,
            "Benchmark Correlation": correlation,
        })

    return pd.DataFrame(results), returns


def calculate_rolling_volatility(returns):
    """Calculate annualized 30-day and 90-day rolling volatility."""

    rolling_volatility = pd.DataFrame(index=returns.index)

    for column in returns.columns:

        rolling_volatility[f"{column}_30D"] = (
            returns[column]
            .rolling(30)
            .std()
            * np.sqrt(TRADING_DAYS)
            * 100
        )

        rolling_volatility[f"{column}_90D"] = (
            returns[column]
            .rolling(90)
            .std()
            * np.sqrt(TRADING_DAYS)
            * 100
        )

    return rolling_volatility


def calculate_periodic_returns(datasets):
    """Calculate monthly and yearly returns."""

    monthly_returns = {}
    yearly_returns = {}

    for name, df in datasets.items():

        close = df["Close"]

        monthly = close.resample("ME").last().pct_change() * 100
        yearly = close.resample("YE").last().pct_change() * 100

        monthly_returns[name] = monthly
        yearly_returns[name] = yearly

    monthly_df = pd.DataFrame(monthly_returns)
    yearly_df = pd.DataFrame(yearly_returns)

    return monthly_df, yearly_df


def plot_rolling_volatility(rolling_volatility):
    """Plot 30-day and 90-day rolling volatility."""

    for window in ["30D", "90D"]:

        plt.figure(figsize=(12, 6))

        for instrument in DATASETS:

            column = f"{instrument}_{window}"

            plt.plot(
                rolling_volatility.index,
                rolling_volatility[column],
                label=instrument,
            )

        plt.title(f"{window} Rolling Annualized Volatility")
        plt.xlabel("Date")
        plt.ylabel("Volatility (%)")
        plt.legend()
        plt.grid(alpha=0.3)
        plt.tight_layout()

        plt.savefig(
            VISUALIZATION_DIR / f"rolling_volatility_{window.lower()}.png",
            dpi=150,
        )

        plt.close()


def plot_monthly_returns(monthly_returns):
    """Plot monthly returns for all instruments."""

    plt.figure(figsize=(13, 6))

    for column in monthly_returns.columns:

        plt.plot(
            monthly_returns.index,
            monthly_returns[column],
            label=column,
            alpha=0.8,
        )

    plt.axhline(0, linewidth=0.8)
    plt.title("Monthly Returns Comparison")
    plt.xlabel("Date")
    plt.ylabel("Monthly Return (%)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        VISUALIZATION_DIR / "monthly_returns.png",
        dpi=150,
    )

    plt.close()


def plot_correlation(returns):
    """Plot daily return correlation heatmap."""

    correlation = returns.corr()

    plt.figure(figsize=(8, 6))

    sns.heatmap(
        correlation,
        annot=True,
        cmap="coolwarm",
        fmt=".2f",
        vmin=-1,
        vmax=1,
    )

    plt.title("Daily Returns Correlation")
    plt.tight_layout()

    plt.savefig(
        VISUALIZATION_DIR / "advanced_return_correlation.png",
        dpi=150,
    )

    plt.close()


def main():
    """Execute advanced financial analytics."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    VISUALIZATION_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading historical market data...")

    datasets = load_market_data()

    print("Calculating advanced financial metrics...")

    metrics, returns = calculate_advanced_metrics(datasets)

    print("\n" + "=" * 100)
    print("STOCKSCOPE - ADVANCED FINANCIAL ANALYTICS")
    print("=" * 100)

    print(metrics.round(4).to_string(index=False))

    metrics.to_csv(
        REPORT_DIR / "advanced_financial_metrics.csv",
        index=False,
    )

    print("\nCalculating rolling volatility...")

    rolling_volatility = calculate_rolling_volatility(returns)

    rolling_volatility.to_csv(
        REPORT_DIR / "rolling_volatility.csv",
    )

    print("Calculating monthly and yearly returns...")

    monthly_returns, yearly_returns = calculate_periodic_returns(
        datasets
    )

    monthly_returns.to_csv(
        REPORT_DIR / "monthly_returns.csv",
    )

    yearly_returns.to_csv(
        REPORT_DIR / "yearly_returns.csv",
    )

    print("Generating advanced visualizations...")

    plot_rolling_volatility(rolling_volatility)
    plot_monthly_returns(monthly_returns)
    plot_correlation(returns)

    print("\nAdvanced analytics completed successfully!")

    print(f"Reports saved in: {REPORT_DIR}")
    print(f"Charts saved in: {VISUALIZATION_DIR}")


if __name__ == "__main__":
    main()
