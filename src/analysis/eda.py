
"""
StockScope - Exploratory Data Analysis

Analyzes historical stock prices, returns, risk and performance.
"""

from pathlib import Path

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


def load_market_data():
    """Load all validated datasets."""

    datasets = {}

    for name, filename in DATASETS.items():

        df = pd.read_csv(RAW_DATA_DIR / filename)

        df["Date"] = pd.to_datetime(df["Date"])
        df = df.set_index("Date").sort_index()

        datasets[name] = df

    return datasets


def calculate_metrics(datasets):
    """Calculate return and risk metrics for each instrument."""

    reports = []

    for name, df in datasets.items():

        close = df["Close"]
        daily_returns = close.pct_change(fill_method=None).dropna()

        total_days = (close.index[-1] - close.index[0]).days
        years = total_days / 365.25

        cagr = (
            (close.iloc[-1] / close.iloc[0]) ** (1 / years) - 1
        ) * 100

        annualized_volatility = (
            daily_returns.std() * (252 ** 0.5) * 100
        )

        # Normalize prices to a starting value of 1
        wealth = close / close.iloc[0]

# Calculate running peak and drawdown
        running_max = wealth.cummax()

        drawdown = (
            (wealth / running_max) - 1
        ) * 100

        max_drawdown = drawdown.min()

        reports.append({
            "Instrument": name,
            "Starting Price": close.iloc[0],
            "Latest Price": close.iloc[-1],
            "Total Return (%)": (
                (close.iloc[-1] / close.iloc[0]) - 1
            ) * 100,
            "CAGR (%)": cagr,
            "Annualized Volatility (%)": annualized_volatility,
            "Maximum Drawdown (%)": max_drawdown,
            "Average Daily Return (%)": daily_returns.mean() * 100,
        })

    return pd.DataFrame(reports)


def plot_price_trends(datasets):
    """Generate individual historical price charts."""

    for name, df in datasets.items():

        plt.figure(figsize=(12, 5))

        plt.plot(df.index, df["Close"], label=name)

        plt.title(f"{name} - Historical Adjusted Closing Price")
        plt.xlabel("Date")
        plt.ylabel("Price (INR)")
        plt.legend()
        plt.grid(alpha=0.3)
        plt.tight_layout()

        plt.savefig(
            VISUALIZATION_DIR / f"{name.lower()}_price_trend.png",
            dpi=150,
        )

        plt.close()


def plot_normalized_performance(datasets):
    """Compare performance from a common starting value of 100."""

    closing_prices = pd.DataFrame({
        name: df["Close"]
        for name, df in datasets.items()
    })

    # Compare only dates available for all instruments
    closing_prices = closing_prices.dropna()

    normalized = closing_prices.div(
        closing_prices.iloc[0]
    ) * 100

    plt.figure(figsize=(12, 6))

    for column in normalized.columns:
        plt.plot(
            normalized.index,
            normalized[column],
            label=column,
        )

    plt.title("Comparative Performance - Starting Value = 100")
    plt.xlabel("Date")
    plt.ylabel("Normalized Value")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        VISUALIZATION_DIR / "comparative_performance.png",
        dpi=150,
    )

    plt.close()


def plot_drawdowns(datasets):
    """Visualize historical drawdowns."""

    plt.figure(figsize=(12, 6))

    for name, df in datasets.items():

        wealth = df["Close"] / df["Close"].iloc[0]

        drawdown = (
            (wealth / wealth.cummax()) - 1
        ) * 100

        plt.plot(drawdown.index, drawdown, label=name)

    plt.title("Historical Drawdown Comparison")
    plt.xlabel("Date")
    plt.ylabel("Drawdown (%)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        VISUALIZATION_DIR / "drawdown_comparison.png",
        dpi=150,
    )

    plt.close()


def plot_return_distributions(datasets):
    """Visualize daily return distributions."""

    plt.figure(figsize=(12, 6))

    for name, df in datasets.items():

        returns = df["Close"].pct_change(
            fill_method=None
        ).dropna() * 100

        sns.kdeplot(
            returns,
            label=name,
            fill=False,
        )

    plt.title("Daily Return Distributions")
    plt.xlabel("Daily Return (%)")
    plt.ylabel("Density")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        VISUALIZATION_DIR / "return_distributions.png",
        dpi=150,
    )

    plt.close()


def plot_return_correlation(datasets):
    """Generate correlation heatmap of daily returns."""

    returns = pd.DataFrame({
        name: df["Close"].pct_change(fill_method=None)
        for name, df in datasets.items()
    }).dropna()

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

    plt.title("Daily Returns Correlation Matrix")
    plt.tight_layout()

    plt.savefig(
        VISUALIZATION_DIR / "return_correlation.png",
        dpi=150,
    )

    plt.close()


def main():
    """Run the complete EDA workflow."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    VISUALIZATION_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading market datasets...")

    datasets = load_market_data()

    print("Calculating financial metrics...")

    summary = calculate_metrics(datasets)

    print("\n" + "=" * 75)
    print("STOCKSCOPE - FIVE YEAR PERFORMANCE SUMMARY")
    print("=" * 75)

    print(summary.round(3).to_string(index=False))

    summary.to_csv(
        REPORT_DIR / "eda_summary.csv",
        index=False,
    )

    print("\nGenerating visualizations...")

    plot_price_trends(datasets)
    plot_normalized_performance(datasets)
    plot_drawdowns(datasets)
    plot_return_distributions(datasets)
    plot_return_correlation(datasets)

    print("\nEDA completed successfully!")
    print(f"Summary saved in: {REPORT_DIR}")
    print(f"Charts saved in: {VISUALIZATION_DIR}")


if __name__ == "__main__":
    main()
