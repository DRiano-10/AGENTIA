from __future__ import annotations

from typing import Any

from app.analytics.benchmark import compute_excess_return
from app.analytics.exposure import (
    compute_position_market_values,
    compute_sector_exposure,
    compute_weights,
    extract_latest_price,
)
from app.analytics.returns import (
    align_return_series_by_date,
    build_return_series,
    build_value_index,
    compute_cumulative_return,
    compute_weighted_portfolio_returns,
)
from app.analytics.risk import compute_annualized_volatility, compute_max_drawdown
from app.repositories.metadata_repository import MetadataRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.prices_repository import PricesRepository


class PortfolioAnalyticsService:
    """Service layer for deterministic portfolio analytics."""

    def __init__(self) -> None:
        self.portfolio_repository = PortfolioRepository()
        self.prices_repository = PricesRepository()
        self.metadata_repository = MetadataRepository()

    def build_summary(
        self,
        benchmark_ticker: str = "SPY",
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        """Build a portfolio analytics summary using stored prices and metadata."""
        positions = self.portfolio_repository.list_active_positions()
        if not positions:
            raise ValueError("No active portfolio positions found.")

        tickers = [position.ticker for position in positions]
        metadata_by_ticker = self.metadata_repository.get_metadata_by_tickers(tickers)

        price_history_by_ticker: dict[str, list[dict[str, Any]]] = {}
        latest_prices_by_ticker: dict[str, float] = {}

        for ticker in tickers:
            history = self.prices_repository.get_price_history(
                ticker=ticker,
                start_date=start_date,
                end_date=end_date,
            )
            if not history:
                continue

            price_history_by_ticker[ticker] = history
            latest_price = extract_latest_price(history)
            if latest_price is not None:
                latest_prices_by_ticker[ticker] = latest_price

        if not latest_prices_by_ticker:
            raise ValueError("No stored price history available for active portfolio positions.")

        position_market_values = compute_position_market_values(positions, latest_prices_by_ticker)
        weights_by_ticker = compute_weights(position_market_values)

        sector_by_ticker = {
            ticker: metadata_by_ticker.get(ticker, {}).get("sector")
            for ticker in weights_by_ticker.keys()
        }
        sector_exposure = compute_sector_exposure(weights_by_ticker, sector_by_ticker)

        return_series_by_ticker = {
            ticker: build_return_series(history)
            for ticker, history in price_history_by_ticker.items()
            if ticker in weights_by_ticker
        }

        aligned_returns = align_return_series_by_date(return_series_by_ticker)
        if not aligned_returns:
            raise ValueError("Unable to align return series across portfolio positions.")

        portfolio_return_series = compute_weighted_portfolio_returns(aligned_returns, weights_by_ticker)
        portfolio_return_values = [float(row["return"]) for row in portfolio_return_series]
        portfolio_cumulative_return = compute_cumulative_return(portfolio_return_values)
        portfolio_value_index = build_value_index(portfolio_return_series)
        portfolio_annualized_volatility = compute_annualized_volatility(portfolio_return_values)
        portfolio_max_drawdown = compute_max_drawdown(portfolio_value_index)

        benchmark_history = self.prices_repository.get_price_history(
            ticker=benchmark_ticker.strip().upper(),
            start_date=start_date,
            end_date=end_date,
        )
        if not benchmark_history:
            raise ValueError(f"No stored price history available for benchmark: {benchmark_ticker}")

        benchmark_return_series = build_return_series(benchmark_history)
        benchmark_returns_by_date = {
            str(row["price_date"]): float(row["return"]) for row in benchmark_return_series
        }

        aligned_portfolio_return_series = [
            {
                "price_date": str(row["price_date"]),
                "return": float(row["return"]),
            }
            for row in portfolio_return_series
            if str(row["price_date"]) in benchmark_returns_by_date
        ]

        aligned_benchmark_return_series = [
            {
                "price_date": str(row["price_date"]),
                "return": benchmark_returns_by_date[str(row["price_date"])],
            }
            for row in portfolio_return_series
            if str(row["price_date"]) in benchmark_returns_by_date
        ]

        if not aligned_benchmark_return_series:
            raise ValueError("Unable to align portfolio and benchmark return series.")

        aligned_benchmark_returns = [
            float(row["return"]) for row in aligned_benchmark_return_series
        ]
        benchmark_cumulative_return = compute_cumulative_return(aligned_benchmark_returns)
        benchmark_value_index = build_value_index(aligned_benchmark_return_series)
        comparison_portfolio_value_index = build_value_index(aligned_portfolio_return_series)
        excess_return = compute_excess_return(
            portfolio_cumulative_return,
            benchmark_cumulative_return,
        )

        comparison_value_index = [
            {
                "price_date": str(portfolio_row["price_date"]),
                "portfolio_value": float(portfolio_row["value"]),
                "benchmark_value": float(benchmark_row["value"]),
            }
            for portfolio_row, benchmark_row in zip(
                comparison_portfolio_value_index,
                benchmark_value_index,
            )
        ]

        return {
            "positions_count": len(position_market_values),
            "weights_by_ticker": weights_by_ticker,
            "sector_exposure": sector_exposure,
            "portfolio_return_series": portfolio_return_series,
            "portfolio_value_index": portfolio_value_index,
            "comparison_value_index": comparison_value_index,
            "portfolio_cumulative_return": portfolio_cumulative_return,
            "portfolio_annualized_volatility": portfolio_annualized_volatility,
            "portfolio_max_drawdown": portfolio_max_drawdown,
            "benchmark_ticker": benchmark_ticker.strip().upper(),
            "benchmark_cumulative_return": benchmark_cumulative_return,
            "excess_return_vs_benchmark": excess_return,
        }
