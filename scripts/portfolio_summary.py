from __future__ import annotations

import argparse
import json

from app.services.portfolio_analytics_service import PortfolioAnalyticsService


def build_parser() -> argparse.ArgumentParser:
    """Create CLI parser for the portfolio summary script."""
    parser = argparse.ArgumentParser(
        description="Build a deterministic portfolio analytics summary."
    )
    parser.add_argument(
        "--benchmark",
        default="SPY",
        help="Benchmark ticker to compare against. Default: SPY",
    )
    parser.add_argument(
        "--start-date",
        default=None,
        help="Optional start date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--end-date",
        default=None,
        help="Optional end date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the full summary as JSON.",
    )
    return parser


def print_human_summary(summary: dict) -> None:
    """Print a concise human-readable portfolio summary."""
    print("\n=== Portfolio Summary ===")
    print(f"Positions count: {summary['positions_count']}")
    print(f"Benchmark: {summary['benchmark_ticker']}")
    print(f"Portfolio cumulative return: {summary['portfolio_cumulative_return']:.4%}")
    print(f"Benchmark cumulative return: {summary['benchmark_cumulative_return']:.4%}")
    print(f"Excess return vs benchmark: {summary['excess_return_vs_benchmark']:.4%}")

    volatility = summary["portfolio_annualized_volatility"]
    if volatility is None:
        print("Portfolio annualized volatility: N/A")
    else:
        print(f"Portfolio annualized volatility: {volatility:.4%}")

    max_drawdown = summary["portfolio_max_drawdown"]
    if max_drawdown is None:
        print("Portfolio max drawdown: N/A")
    else:
        print(f"Portfolio max drawdown: {max_drawdown:.4%}")

    print("\nWeights by ticker:")
    for ticker, weight in sorted(summary["weights_by_ticker"].items()):
        print(f"  - {ticker}: {weight:.4%}")

    print("\nSector exposure:")
    for sector, weight in sorted(summary["sector_exposure"].items()):
        print(f"  - {sector}: {weight:.4%}")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    service = PortfolioAnalyticsService()
    summary = service.build_summary(
        benchmark_ticker=args.benchmark,
        start_date=args.start_date,
        end_date=args.end_date,
    )

    if args.json:
        print(json.dumps(summary, indent=2, default=str))
    else:
        print_human_summary(summary)


if __name__ == "__main__":
    main()