from __future__ import annotations

import math

import numpy as np
import pytest

from app.optimization.optimizer import OptimizationConstraints, optimize_portfolio


def build_returns_matrix(observation_count: int) -> np.ndarray:
    """Build a deterministic aligned return matrix for optimizer tests."""
    asset_a = np.array(
        [0.0009 + ((index % 5) - 2) * 0.00018 for index in range(observation_count)],
        dtype=float,
    )
    asset_b = np.array(
        [0.0007 + ((index % 7) - 3) * 0.00014 for index in range(observation_count)],
        dtype=float,
    )
    asset_c = np.array(
        [0.0008 + ((index % 6) - 2) * 0.00012 for index in range(observation_count)],
        dtype=float,
    )
    return np.column_stack([asset_a, asset_b, asset_c])


def build_current_weights() -> dict[str, float]:
    """Return a deterministic current weight map for tests."""
    return {"AAPL": 0.4, "MSFT": 0.35, "XOM": 0.25}


def build_sector_map() -> dict[str, str]:
    """Return a deterministic sector mapping for tests."""
    return {
        "AAPL": "Technology",
        "MSFT": "Technology",
        "XOM": "Energy",
    }


def test_min_variance_returns_valid_weights() -> None:
    constraints = OptimizationConstraints(
        min_cash_weight=0.0,
        max_weight_per_asset=0.60,
        max_weight_per_sector=0.80,
    )

    result = optimize_portfolio(
        model_name="min_variance",
        tickers=["AAPL", "MSFT", "XOM"],
        aligned_returns=build_returns_matrix(120),
        current_weights_by_ticker=build_current_weights(),
        sector_by_ticker=build_sector_map(),
        lookback_days_used=120,
        constraints=constraints,
    )

    optimal_weights = result["optimal_weights_by_ticker"]
    assert result["model_name"] == "min_variance"
    assert set(optimal_weights) == {"AAPL", "MSFT", "XOM"}
    assert all(weight >= -1e-8 for weight in optimal_weights.values())
    assert math.isclose(
        sum(optimal_weights.values()) + result["cash_weight"],
        1.0,
        rel_tol=1e-6,
        abs_tol=1e-6,
    )


def test_max_sharpe_returns_valid_weights() -> None:
    constraints = OptimizationConstraints(
        min_cash_weight=0.0,
        max_weight_per_asset=0.60,
        max_weight_per_sector=0.80,
        risk_free_rate=0.0,
    )

    result = optimize_portfolio(
        model_name="max_sharpe",
        tickers=["AAPL", "MSFT", "XOM"],
        aligned_returns=build_returns_matrix(120),
        current_weights_by_ticker=build_current_weights(),
        sector_by_ticker=build_sector_map(),
        lookback_days_used=120,
        constraints=constraints,
    )

    optimal_weights = result["optimal_weights_by_ticker"]
    assert result["model_name"] == "max_sharpe"
    assert set(optimal_weights) == {"AAPL", "MSFT", "XOM"}
    assert all(weight >= -1e-8 for weight in optimal_weights.values())
    assert result["expected_portfolio_sharpe"] > 0
    assert math.isclose(
        sum(optimal_weights.values()) + result["cash_weight"],
        1.0,
        rel_tol=1e-6,
        abs_tol=1e-6,
    )


def test_asset_max_cap_is_respected() -> None:
    constraints = OptimizationConstraints(
        min_cash_weight=0.0,
        max_weight_per_asset=0.35,
        max_weight_per_sector=0.80,
    )

    result = optimize_portfolio(
        model_name="min_variance",
        tickers=["AAPL", "MSFT", "XOM"],
        aligned_returns=build_returns_matrix(120),
        current_weights_by_ticker=build_current_weights(),
        sector_by_ticker=build_sector_map(),
        lookback_days_used=120,
        constraints=constraints,
    )

    assert all(weight <= 0.35 + 1e-6 for weight in result["optimal_weights_by_ticker"].values())


def test_sector_max_cap_is_respected() -> None:
    constraints = OptimizationConstraints(
        min_cash_weight=0.0,
        max_weight_per_asset=0.60,
        max_weight_per_sector=0.45,
    )

    result = optimize_portfolio(
        model_name="min_variance",
        tickers=["AAPL", "MSFT", "XOM"],
        aligned_returns=build_returns_matrix(120),
        current_weights_by_ticker=build_current_weights(),
        sector_by_ticker=build_sector_map(),
        lookback_days_used=120,
        constraints=constraints,
    )

    assert result["optimal_sector_weights_by_name"]["Technology"] <= 0.45 + 1e-6
    assert result["cash_weight"] >= 0.10 - 1e-6


def test_cash_floor_is_respected() -> None:
    constraints = OptimizationConstraints(
        min_cash_weight=0.20,
        max_weight_per_asset=0.60,
        max_weight_per_sector=0.80,
    )

    result = optimize_portfolio(
        model_name="max_sharpe",
        tickers=["AAPL", "MSFT", "XOM"],
        aligned_returns=build_returns_matrix(120),
        current_weights_by_ticker=build_current_weights(),
        sector_by_ticker=build_sector_map(),
        lookback_days_used=120,
        constraints=constraints,
    )

    assert result["cash_weight"] >= 0.20 - 1e-6
    assert math.isclose(
        sum(result["optimal_weights_by_ticker"].values()) + result["cash_weight"],
        1.0,
        rel_tol=1e-6,
        abs_tol=1e-6,
    )


def test_optimizer_fails_when_history_is_insufficient() -> None:
    with pytest.raises(ValueError, match="at least 60 aligned daily return observations"):
        optimize_portfolio(
            model_name="min_variance",
            tickers=["AAPL", "MSFT", "XOM"],
            aligned_returns=build_returns_matrix(59),
            current_weights_by_ticker=build_current_weights(),
            sector_by_ticker=build_sector_map(),
            lookback_days_used=59,
            constraints=OptimizationConstraints(),
        )


def test_optimizer_sets_warning_below_preferred_lookback() -> None:
    result = optimize_portfolio(
        model_name="min_variance",
        tickers=["AAPL", "MSFT", "XOM"],
        aligned_returns=build_returns_matrix(80),
        current_weights_by_ticker=build_current_weights(),
        sector_by_ticker=build_sector_map(),
        lookback_days_used=80,
        constraints=OptimizationConstraints(),
    )

    assert result["warning_flag"] is True
    assert "below the preferred 252-day lookback" in str(result["warning_message"])
