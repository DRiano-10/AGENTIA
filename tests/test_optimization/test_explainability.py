from __future__ import annotations

from app.optimization.explainability import (
    CASH_ABOVE_MINIMUM_MESSAGE,
    MAX_SHARPE_INTERPRETATION,
    MIN_VARIANCE_INTERPRETATION,
    build_optimization_explainability,
)
from app.optimization.optimizer import OptimizationConstraints


def test_build_optimization_explainability_identifies_binding_constraints() -> None:
    constraints = OptimizationConstraints(
        min_cash_weight=0.05,
        max_weight_per_asset=0.40,
        max_weight_per_sector=0.60,
    )
    result = {
        "model_name": "min_variance",
        "current_weights_by_ticker": {
            "AAPL": 0.30,
            "MSFT": 0.35,
            "JNJ": 0.30,
            "XOM": 0.05,
        },
        "optimal_weights_by_ticker": {
            "AAPL": 0.40,
            "MSFT": 0.20,
            "JNJ": 0.395,
            "XOM": 0.0,
        },
        "rebalance_gap_by_ticker": {
            "AAPL": 0.10,
            "MSFT": -0.15,
            "JNJ": 0.095,
            "XOM": -0.05,
        },
        "optimal_sector_weights_by_name": {
            "Energy": 0.0,
            "Health Care": 0.395,
            "Technology": 0.60,
        },
        "cash_weight": 0.105,
    }

    explainability = build_optimization_explainability(
        result=result,
        constraints=constraints,
    )

    assert explainability["interpretation_message"] == MIN_VARIANCE_INTERPRETATION
    assert explainability["binding_asset_caps"] == ["AAPL", "JNJ"]
    assert explainability["binding_sector_caps"] == ["Technology"]
    assert explainability["zero_weight_assets"] == ["XOM"]
    assert explainability["cash_above_minimum_flag"] is True
    assert explainability["cash_above_minimum_message"] == CASH_ABOVE_MINIMUM_MESSAGE
    assert [row["ticker"] for row in explainability["largest_increases"]] == ["AAPL", "JNJ"]
    assert [row["ticker"] for row in explainability["largest_decreases"]] == ["MSFT", "XOM"]


def test_build_optimization_explainability_limits_top_moves_to_three() -> None:
    constraints = OptimizationConstraints(
        min_cash_weight=0.0,
        max_weight_per_asset=0.40,
        max_weight_per_sector=0.60,
    )
    result = {
        "model_name": "max_sharpe",
        "current_weights_by_ticker": {
            "AAPL": 0.25,
            "MSFT": 0.25,
            "NVDA": 0.20,
            "XOM": 0.15,
            "JNJ": 0.15,
        },
        "optimal_weights_by_ticker": {
            "AAPL": 0.35,
            "MSFT": 0.30,
            "NVDA": 0.25,
            "XOM": 0.05,
            "JNJ": 0.05,
        },
        "rebalance_gap_by_ticker": {
            "AAPL": 0.10,
            "MSFT": 0.05,
            "NVDA": 0.05,
            "XOM": -0.10,
            "JNJ": -0.10,
        },
        "optimal_sector_weights_by_name": {
            "Energy": 0.05,
            "Health Care": 0.05,
            "Technology": 0.90,
        },
        "cash_weight": 0.0,
    }

    explainability = build_optimization_explainability(
        result=result,
        constraints=constraints,
    )

    assert explainability["interpretation_message"] == MAX_SHARPE_INTERPRETATION
    assert explainability["cash_above_minimum_flag"] is False
    assert explainability["cash_above_minimum_message"] is None
    assert len(explainability["largest_increases"]) == 3
    assert len(explainability["largest_decreases"]) == 2
