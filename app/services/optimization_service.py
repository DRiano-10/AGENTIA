from __future__ import annotations

from typing import Any

import numpy as np

from app.analytics.exposure import (
    compute_position_market_values,
    compute_weights,
    extract_latest_price,
)
from app.analytics.returns import align_return_series_by_date, build_return_series
from app.optimization.explainability import build_optimization_explainability
from app.optimization.optimizer import (
    MIN_REQUIRED_OBSERVATIONS,
    OptimizationConstraints,
    optimize_portfolio,
)
from app.repositories.metadata_repository import MetadataRepository
from app.repositories.portfolio_repository import PortfolioPosition, PortfolioRepository
from app.repositories.prices_repository import PricesRepository


class OptimizationService:
    """Service layer for deterministic V1 portfolio optimization."""

    def __init__(self) -> None:
        self.portfolio_repository = PortfolioRepository()
        self.prices_repository = PricesRepository()
        self.metadata_repository = MetadataRepository()

    def optimize_portfolio(
        self,
        model_name: str = "min_variance",
        lookback_days: int = 252,
        max_weight_per_asset: float = 0.40,
        max_weight_per_sector: float = 0.60,
        min_cash_weight: float = 0.0,
        risk_free_rate: float = 0.0,
    ) -> dict[str, Any]:
        """Build an optimization result from stored portfolio, price, and metadata data."""
        if lookback_days < MIN_REQUIRED_OBSERVATIONS:
            raise ValueError(
                "lookback_days must be at least "
                f"{MIN_REQUIRED_OBSERVATIONS} to run optimization."
            )

        positions = self.portfolio_repository.list_active_positions()
        if not positions:
            raise ValueError("No active portfolio positions found.")

        metadata_by_ticker = self.metadata_repository.get_metadata_by_tickers(
            [position.ticker for position in positions]
        )

        (
            eligible_positions,
            return_series_by_ticker,
            latest_prices_by_ticker,
            sector_by_ticker,
            excluded_tickers_by_reason,
        ) = self._collect_eligible_holdings(
            positions=positions,
            metadata_by_ticker=metadata_by_ticker,
            lookback_days=lookback_days,
        )

        if not eligible_positions:
            raise ValueError(
                "No eligible active holdings available for optimization after applying "
                "support and history filters."
            )

        position_market_values = compute_position_market_values(
            eligible_positions,
            latest_prices_by_ticker,
        )
        current_weights_by_ticker = compute_weights(position_market_values)
        if not current_weights_by_ticker:
            raise ValueError("Unable to compute current weights from stored prices.")

        included_tickers = list(current_weights_by_ticker.keys())
        aligned_returns = align_return_series_by_date(
            {
                ticker: return_series_by_ticker[ticker]
                for ticker in included_tickers
            }
        )
        lookback_days_used = len(aligned_returns)
        if lookback_days_used < MIN_REQUIRED_OBSERVATIONS:
            raise ValueError(
                "Unable to build at least "
                f"{MIN_REQUIRED_OBSERVATIONS} aligned daily return observations across "
                "eligible holdings."
            )

        returns_matrix = np.asarray(
            [
                [float(row[ticker]) for ticker in included_tickers]
                for row in aligned_returns
            ],
            dtype=float,
        )

        constraints = OptimizationConstraints(
            min_cash_weight=min_cash_weight,
            max_weight_per_asset=max_weight_per_asset,
            max_weight_per_sector=max_weight_per_sector,
            risk_free_rate=risk_free_rate,
        )
        result = optimize_portfolio(
            model_name=model_name,
            tickers=included_tickers,
            aligned_returns=returns_matrix,
            current_weights_by_ticker=current_weights_by_ticker,
            sector_by_ticker=sector_by_ticker,
            lookback_days_used=lookback_days_used,
            constraints=constraints,
        )
        explainability = build_optimization_explainability(
            result=result,
            constraints=constraints,
        )
        result.update(explainability)

        result["included_tickers"] = included_tickers
        result["excluded_tickers_by_reason"] = excluded_tickers_by_reason
        result["positions_considered"] = len(positions)
        return result

    def _collect_eligible_holdings(
        self,
        positions: list[PortfolioPosition],
        metadata_by_ticker: dict[str, dict[str, Any]],
        lookback_days: int,
    ) -> tuple[
        list[PortfolioPosition],
        dict[str, list[dict[str, float | str]]],
        dict[str, float],
        dict[str, str],
        dict[str, str],
    ]:
        """Collect holdings that are eligible for V1 optimization."""
        eligible_positions: list[PortfolioPosition] = []
        return_series_by_ticker: dict[str, list[dict[str, float | str]]] = {}
        latest_prices_by_ticker: dict[str, float] = {}
        sector_by_ticker: dict[str, str] = {}
        excluded_tickers_by_reason: dict[str, str] = {}

        for position in positions:
            ticker = position.ticker
            metadata = metadata_by_ticker.get(ticker)
            if metadata is None:
                excluded_tickers_by_reason[ticker] = "Missing asset metadata."
                continue

            if metadata.get("asset_type") != "stock" or metadata.get("is_supported_v1") != 1:
                excluded_tickers_by_reason[ticker] = "Unsupported asset type for V1 optimization."
                continue

            price_history = self.prices_repository.get_price_history(ticker=ticker)
            if not price_history:
                excluded_tickers_by_reason[ticker] = "Missing stored price history."
                continue

            latest_price = extract_latest_price(price_history)
            if latest_price is None:
                excluded_tickers_by_reason[ticker] = "Missing latest stored price."
                continue

            return_series = build_return_series(price_history)
            clipped_return_series = return_series[-lookback_days:]
            if len(clipped_return_series) < MIN_REQUIRED_OBSERVATIONS:
                excluded_tickers_by_reason[ticker] = (
                    "Insufficient return history. Need at least "
                    f"{MIN_REQUIRED_OBSERVATIONS} daily observations."
                )
                continue

            eligible_positions.append(position)
            return_series_by_ticker[ticker] = clipped_return_series
            latest_prices_by_ticker[ticker] = latest_price
            sector_by_ticker[ticker] = str(metadata.get("sector") or "Unknown")

        return (
            eligible_positions,
            return_series_by_ticker,
            latest_prices_by_ticker,
            sector_by_ticker,
            excluded_tickers_by_reason,
        )
