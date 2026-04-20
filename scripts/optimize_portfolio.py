from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.optimization_service import OptimizationService


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for the V1 optimization backend."""
    parser = argparse.ArgumentParser(
        description="Run deterministic V1 portfolio optimization on active holdings."
    )
    parser.add_argument(
        "--model",
        choices=["min_variance", "max_sharpe"],
        default="min_variance",
        help="Optimization model to run.",
    )
    parser.add_argument(
        "--lookback-days",
        type=int,
        default=252,
        help="Requested daily return lookback window.",
    )
    parser.add_argument(
        "--max-weight-per-asset",
        type=float,
        default=0.40,
        help="Maximum allowed weight per asset.",
    )
    parser.add_argument(
        "--max-weight-per-sector",
        type=float,
        default=0.60,
        help="Maximum allowed weight per sector.",
    )
    parser.add_argument(
        "--min-cash-weight",
        type=float,
        default=0.0,
        help="Minimum required cash allocation.",
    )
    parser.add_argument(
        "--risk-free-rate",
        type=float,
        default=0.0,
        help="Annual risk-free rate used for maximum Sharpe optimization.",
    )
    return parser


def _format_percent(value: float) -> str:
    """Format a decimal value as a percentage string."""
    return f"{value:.2%}"


def _build_sector_width(result: dict[str, object]) -> int:
    """Return a readable fixed width for the sector column."""
    sector_by_ticker = result["sector_by_ticker"]
    sector_lengths = [len(str(sector)) for sector in sector_by_ticker.values()]
    return max(len("Sector"), max(sector_lengths, default=0))


def _print_weight_table(result: dict[str, object]) -> None:
    """Print current, optimal, and rebalance weights by ticker."""
    current_weights = result["current_weights_by_ticker"]
    optimal_weights = result["optimal_weights_by_ticker"]
    rebalance_gap = result["rebalance_gap_by_ticker"]
    sector_by_ticker = result["sector_by_ticker"]
    sector_width = _build_sector_width(result)

    print("")
    print(
        f"{'Ticker':<6}  {'Sector':<{sector_width}}  {'Current':>9}  "
        f"{'Optimal':>9}  {'Gap':>9}"
    )
    print(
        f"{'-' * 6}  {'-' * sector_width}  {'-' * 9}  "
        f"{'-' * 9}  {'-' * 9}"
    )
    for ticker in current_weights:
        sector = str(sector_by_ticker[ticker])
        print(
            f"{ticker:<6}  "
            f"{sector:<{sector_width}}  "
            f"{_format_percent(float(current_weights[ticker])):>9}  "
            f"{_format_percent(float(optimal_weights[ticker])):>9}  "
            f"{_format_percent(float(rebalance_gap[ticker])):>9}"
        )


def _print_exclusions(result: dict[str, object]) -> None:
    """Print any excluded tickers from the optimization universe."""
    exclusions = result.get("excluded_tickers_by_reason", {})
    if not exclusions:
        return

    print("")
    print("Excluded Holdings")
    print("-----------------")
    for ticker, reason in exclusions.items():
        print(f"- {ticker}: {reason}")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    service = OptimizationService()
    result = service.optimize_portfolio(
        model_name=args.model,
        lookback_days=args.lookback_days,
        max_weight_per_asset=args.max_weight_per_asset,
        max_weight_per_sector=args.max_weight_per_sector,
        min_cash_weight=args.min_cash_weight,
        risk_free_rate=args.risk_free_rate,
    )

    print(f"Model: {result['model_name']}")
    print(f"Lookback used: {result['lookback_days_used']} days")
    if result["model_name"] == "min_variance":
        print(
            "Interpretation: minimum variance over the maximum feasible risky sleeve "
            "allowed by the active cash, asset, and sector constraints."
        )
    print(f"Cash weight: {_format_percent(float(result['cash_weight']))}")
    print(
        "Expected annual return: "
        f"{_format_percent(float(result['expected_portfolio_return']))}"
    )
    print(
        "Expected annual volatility: "
        f"{_format_percent(float(result['expected_portfolio_volatility']))}"
    )
    print(
        "Expected Sharpe: "
        f"{float(result['expected_portfolio_sharpe']):.4f}"
    )

    warning_message = result.get("warning_message")
    if warning_message:
        print("")
        print(f"Warning: {warning_message}")

    _print_exclusions(result)
    _print_weight_table(result)


if __name__ == "__main__":
    main()
