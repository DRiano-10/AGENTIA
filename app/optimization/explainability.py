from __future__ import annotations

from typing import Any, Mapping

from app.optimization.optimizer import OptimizationConstraints


EXPLAINABILITY_TOLERANCE = 0.005

MIN_VARIANCE_INTERPRETATION = (
    "Minimum variance over the maximum feasible risky sleeve allowed by the active constraints."
)
MAX_SHARPE_INTERPRETATION = (
    "Maximum Sharpe allocation over the feasible risky sleeve using historical annualized "
    "mean returns and covariance."
)
CASH_ABOVE_MINIMUM_MESSAGE = (
    "Cash above the minimum is being forced by the active allocation constraints, not chosen "
    "as a discretionary signal."
)


def build_optimization_explainability(
    result: Mapping[str, Any],
    constraints: OptimizationConstraints,
    tolerance: float = EXPLAINABILITY_TOLERANCE,
) -> dict[str, Any]:
    """Build deterministic explainability diagnostics for an optimization result."""
    model_name = str(result["model_name"])
    interpretation_message = _get_interpretation_message(model_name)

    current_weights_by_ticker = {
        str(ticker): float(weight)
        for ticker, weight in dict(result["current_weights_by_ticker"]).items()
    }
    optimal_weights_by_ticker = {
        str(ticker): float(weight)
        for ticker, weight in dict(result["optimal_weights_by_ticker"]).items()
    }
    rebalance_gap_by_ticker = {
        str(ticker): float(gap)
        for ticker, gap in dict(result["rebalance_gap_by_ticker"]).items()
    }
    optimal_sector_weights_by_name = {
        str(sector): float(weight)
        for sector, weight in dict(result["optimal_sector_weights_by_name"]).items()
    }
    cash_weight = float(result["cash_weight"])

    binding_asset_caps = sorted(
        [
            ticker
            for ticker, weight in optimal_weights_by_ticker.items()
            if weight >= constraints.max_weight_per_asset - tolerance
        ]
    )
    binding_sector_caps = sorted(
        [
            sector
            for sector, weight in optimal_sector_weights_by_name.items()
            if weight >= constraints.max_weight_per_sector - tolerance
        ]
    )
    zero_weight_assets = sorted(
        [
            ticker
            for ticker, weight in optimal_weights_by_ticker.items()
            if weight <= tolerance
        ]
    )

    cash_above_minimum_flag = cash_weight > constraints.min_cash_weight + tolerance
    cash_above_minimum_message = (
        CASH_ABOVE_MINIMUM_MESSAGE if cash_above_minimum_flag else None
    )

    largest_increases = _build_top_rebalance_moves(
        rebalance_gap_by_ticker=rebalance_gap_by_ticker,
        current_weights_by_ticker=current_weights_by_ticker,
        optimal_weights_by_ticker=optimal_weights_by_ticker,
        direction="increase",
    )
    largest_decreases = _build_top_rebalance_moves(
        rebalance_gap_by_ticker=rebalance_gap_by_ticker,
        current_weights_by_ticker=current_weights_by_ticker,
        optimal_weights_by_ticker=optimal_weights_by_ticker,
        direction="decrease",
    )

    return {
        "interpretation_message": interpretation_message,
        "binding_asset_caps": binding_asset_caps,
        "binding_sector_caps": binding_sector_caps,
        "zero_weight_assets": zero_weight_assets,
        "cash_above_minimum_flag": cash_above_minimum_flag,
        "cash_above_minimum_message": cash_above_minimum_message,
        "largest_increases": largest_increases,
        "largest_decreases": largest_decreases,
    }


def _get_interpretation_message(model_name: str) -> str:
    """Return the fixed interpretation text for the selected V1 model."""
    if model_name == "min_variance":
        return MIN_VARIANCE_INTERPRETATION
    if model_name == "max_sharpe":
        return MAX_SHARPE_INTERPRETATION
    raise ValueError(f"Unsupported optimization model for explainability: {model_name}")


def _build_top_rebalance_moves(
    rebalance_gap_by_ticker: dict[str, float],
    current_weights_by_ticker: dict[str, float],
    optimal_weights_by_ticker: dict[str, float],
    direction: str,
) -> list[dict[str, float | str]]:
    """Return the top three positive or negative rebalance moves by absolute magnitude."""
    if direction not in {"increase", "decrease"}:
        raise ValueError("direction must be 'increase' or 'decrease'.")

    selected_tickers = [
        ticker
        for ticker, gap in rebalance_gap_by_ticker.items()
        if (gap > 0.0 if direction == "increase" else gap < 0.0)
    ]
    sorted_tickers = sorted(
        selected_tickers,
        key=lambda ticker: (-abs(rebalance_gap_by_ticker[ticker]), ticker),
    )

    return [
        {
            "ticker": ticker,
            "current_weight": current_weights_by_ticker[ticker],
            "optimal_weight": optimal_weights_by_ticker[ticker],
            "rebalance_gap": rebalance_gap_by_ticker[ticker],
        }
        for ticker in sorted_tickers[:3]
    ]
