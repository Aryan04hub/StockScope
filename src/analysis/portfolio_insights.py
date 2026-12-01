
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# --------------------------------------------------
# 1. PROJECT PATHS AND SETTINGS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "reports"
VISUALIZATIONS_DIR = PROJECT_ROOT / "visualizations"

VISUALIZATIONS_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")

COLORS = {
    "RELIANCE": "#2563EB",
    "TCS": "#EA580C",
    "NIFTY50": "#16A34A",
}

RISK_FREE_RATE = 6.0
ROLLING_WINDOW = 90


# --------------------------------------------------
# 2. LOAD EXISTING SQL REPORTS
# --------------------------------------------------

def load_reports():
    """Load the existing SQL analytics CSV reports."""

    daily = pd.read_csv(
        REPORTS_DIR / "sql_daily_returns.csv",
        parse_dates=["trade_date"],
    )

    monthly = pd.read_csv(
        REPORTS_DIR / "sql_monthly_returns.csv",
    )

    benchmark = pd.read_csv(
        REPORTS_DIR / "sql_benchmark_comparison.csv",
    )

    risk = pd.read_csv(
        REPORTS_DIR / "sql_risk_summary.csv",
    )

    # Standardize symbols and sort observations.
    for dataframe in [daily, monthly, benchmark, risk]:
        dataframe["symbol"] = dataframe["symbol"].str.strip()

    daily = daily.sort_values(["symbol", "trade_date"])

    return daily, monthly, benchmark, risk


# --------------------------------------------------
# 3. MONTHLY RETURNS HEATMAP
# --------------------------------------------------

def create_monthly_heatmap(monthly):
    """Compare monthly returns across years and instruments."""

    month_names = {
        1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr",
        5: "May", 6: "Jun", 7: "Jul", 8: "Aug",
        9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
    }

    fig, axes = plt.subplots(
        1, 3,
        figsize=(19, 7),
        sharey=True,
    )

    instruments = ["RELIANCE", "TCS", "NIFTY50"]

    for ax, symbol in zip(axes, instruments):
        subset = monthly[monthly["symbol"] == symbol].copy()

        pivot = subset.pivot(
            index="year",
            columns="month",
            values="monthly_return_pct",
        )

        pivot = pivot.reindex(columns=range(1, 13))
        pivot.columns = [month_names[m] for m in pivot.columns]

        sns.heatmap(
            pivot,
            annot=True,
            fmt=".1f",
            cmap="RdYlGn",
            center=0,
            linewidths=0.5,
            mask=pivot.isna(),
            cbar=ax is axes[-1],
            ax=ax,
        )

        ax.set_title(f"{symbol} Monthly Returns (%)")
        ax.set_xlabel("Month")
        ax.set_ylabel("Year" if ax is axes[0] else "")

    fig.suptitle(
        "Monthly Return Performance Heatmap",
        fontsize=17,
        fontweight="bold",
    )

    plt.tight_layout()
    plt.savefig(
        VISUALIZATIONS_DIR / "monthly_returns_heatmap.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


# --------------------------------------------------
# 4. CUMULATIVE GROWTH OF ₹10,000
# --------------------------------------------------

def create_cumulative_growth_chart(daily):
    """Show the growth of an initial ₹10,000 investment."""

    returns = daily.pivot(
        index="trade_date",
        columns="symbol",
        values="daily_return_pct",
    ).sort_index()

    wealth = (1 + returns / 100).cumprod() * 10000

    fig, ax = plt.subplots(figsize=(14, 7))

    for symbol in ["RELIANCE", "TCS", "NIFTY50"]:
        if symbol in wealth.columns:
            ax.plot(
                wealth.index,
                wealth[symbol],
                label=symbol,
                color=COLORS[symbol],
                linewidth=2,
            )

    ax.axhline(
        10000,
        linestyle="--",
        linewidth=1,
        color="grey",
        label="Initial Investment",
    )

    ax.set_title(
        "Growth of INR 10,000: Stock vs NIFTY 50",
        fontsize=16,
        fontweight="bold",
    )
    ax.set_xlabel("Date")
    ax.set_ylabel("Portfolio Value (INR)")
    ax.legend()
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        VISUALIZATIONS_DIR / "cumulative_growth_10000.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()

    # Export final simulated values.
    final_values = wealth.iloc[-1].rename(
        "final_value_inr"
    ).reset_index()

    final_values.to_csv(
        REPORTS_DIR / "cumulative_growth_summary.csv",
        index=False,
    )


# --------------------------------------------------
# 5. RISK-RETURN COMPARISON
# --------------------------------------------------

def create_risk_return_chart(risk):
    """Compare annualized return against annualized volatility."""

    fig, ax = plt.subplots(figsize=(10, 7))

    for _, row in risk.iterrows():
        symbol = row["symbol"]

        x = row["annualized_volatility_pct"]
        y = row["annualized_avg_return_pct"]

        ax.scatter(
            x,
            y,
            s=180,
            color=COLORS.get(symbol, "grey"),
            edgecolor="black",
            label=symbol,
        )

        ax.annotate(
            symbol,
            (x, y),
            xytext=(8, 8),
            textcoords="offset points",
            fontsize=10,
        )

    ax.axhline(0, color="grey", linestyle="--", linewidth=1)

    ax.set_title(
        "Risk vs Return Comparison",
        fontsize=16,
        fontweight="bold",
    )
    ax.set_xlabel("Annualized Volatility (%)")
    ax.set_ylabel("Annualized Average Return (%)")
    ax.legend()
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        VISUALIZATIONS_DIR / "risk_return_comparison.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


# --------------------------------------------------
# 6. BENCHMARK OUTPERFORMANCE ANALYSIS
# --------------------------------------------------

def create_benchmark_outperformance_chart(benchmark):
    """Measure how frequently stocks outperform NIFTY 50."""

    summary = (
        benchmark.groupby("symbol")
        .agg(
            total_months=("performance_status", "count"),
            outperformed_months=(
                "performance_status",
                lambda values: (values == "Outperformed").sum(),
            ),
            average_excess_return_pct=(
                "excess_return_pct",
                "mean",
            ),
        )
        .reset_index()
    )

    summary["outperformance_rate_pct"] = (
        summary["outperformed_months"]
        / summary["total_months"]
        * 100
    )

    summary.to_csv(
        REPORTS_DIR / "benchmark_outperformance_summary.csv",
        index=False,
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        summary["symbol"],
        summary["outperformance_rate_pct"],
        color=[
            COLORS.get(symbol, "grey")
            for symbol in summary["symbol"]
        ],
        edgecolor="black",
    )

    for bar, value in zip(
        bars,
        summary["outperformance_rate_pct"],
    ):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f"{value:.1f}%",
            ha="center",
            fontweight="bold",
        )

    ax.set_title(
        "Monthly Outperformance vs NIFTY 50",
        fontsize=16,
        fontweight="bold",
    )
    ax.set_xlabel("Stock")
    ax.set_ylabel("Months Outperformed (%)")
    ax.set_ylim(0, 100)
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        VISUALIZATIONS_DIR / "benchmark_outperformance.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()

    return summary


# --------------------------------------------------
# 7. 90-OBSERVATION ROLLING BENCHMARK CORRELATION
# --------------------------------------------------

def create_rolling_correlation_chart(daily):
    """Show how stock correlation with NIFTY 50 changes over time."""

    returns = daily.pivot(
        index="trade_date",
        columns="symbol",
        values="daily_return_pct",
    ).sort_index()

    if "NIFTY50" not in returns.columns:
        raise ValueError("NIFTY50 data is missing from daily returns.")

    fig, ax = plt.subplots(figsize=(14, 7))

    for symbol in ["RELIANCE", "TCS"]:
        if symbol not in returns.columns:
            continue

        rolling_corr = (
            returns[symbol]
            .rolling(ROLLING_WINDOW, min_periods=60)
            .corr(returns["NIFTY50"])
        )

        ax.plot(
            rolling_corr.index,
            rolling_corr,
            label=symbol,
            color=COLORS[symbol],
            linewidth=1.8,
        )

    ax.axhline(
        0,
        color="grey",
        linestyle="--",
        linewidth=1,
    )

    ax.set_title(
        "90-Observation Rolling Correlation with NIFTY 50",
        fontsize=16,
        fontweight="bold",
    )
    ax.set_xlabel("Date")
    ax.set_ylabel("Correlation Coefficient")
    ax.set_ylim(-1, 1)
    ax.legend()
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        VISUALIZATIONS_DIR / "rolling_benchmark_correlation.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


# --------------------------------------------------
# 8. RUN ALL ANALYSES
# --------------------------------------------------

def main():
    print("\nSTOCKSCOPE - PORTFOLIO INSIGHTS")
    print("=" * 50)

    daily, monthly, benchmark, risk = load_reports()

    print("Existing SQL reports loaded successfully.")

    create_monthly_heatmap(monthly)
    print("1. Monthly returns heatmap generated.")

    create_cumulative_growth_chart(daily)
    print("2. Cumulative growth chart generated.")

    create_risk_return_chart(risk)
    print("3. Risk-return comparison generated.")

    outperformance = create_benchmark_outperformance_chart(
        benchmark
    )
    print("4. Benchmark outperformance analysis generated.")

    create_rolling_correlation_chart(daily)
    print("5. Rolling benchmark correlation generated.")

    print("\nOUTPERFORMANCE SUMMARY")
    print(outperformance.to_string(index=False))

    print("\nAll new visualizations saved in:")
    print(VISUALIZATIONS_DIR)

    print("\nAll new summary reports saved in:")
    print(REPORTS_DIR)


if __name__ == "__main__":
    main()
