from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import cvxpy as cp
import numpy as np


ANNUALIZATION_FACTOR = 252
MIN_REQUIRED_OBSERVATIONS = 60
PREFERRED_LOOKBACK_DAYS = 252
SUPPORTED_MODELS = {"min_variance", "max_sharpe"}


@dataclass(frozen=True)
class OptimizationConstraints:
    """V1 constraint parameters for portfolio optimization."""

    min_cash_weight: float = 0.0
    max_weight_per_asset: float = 0.40
    max_weight_per_sector: float = 0.60
    risk_free_rate: float = 0.0


def optimize_portfolio(
    model_name: str,
    tickers: list[str],
    aligned_returns: np.ndarray | list[list[float]],
    current_weights_by_ticker: dict[str, float],
    sector_by_ticker: dict[str, str | None],
    lookback_days_used: int,
    constraints: OptimizationConstraints | None = None,
) -> dict[str, Any]:
    """Optimize a portfolio over the active holdings universe."""
    normalized_model_name = model_name.strip().lower()
    if normalized_model_name not in SUPPORTED_MODELS:
        raise ValueError(
            "Unsupported optimization model. Expected one of: "
            f"{', '.join(sorted(SUPPORTED_MODELS))}."
        )

    if not tickers:
        raise ValueError("At least one ticker is required for optimization.")

    if len(set(tickers)) != len(tickers):
        raise ValueError("Duplicate tickers are not allowed in the optimization universe.")

    resolved_constraints = constraints or OptimizationConstraints()
    _validate_constraints(resolved_constraints)

    returns_matrix = np.asarray(aligned_returns, dtype=float)
    if returns_matrix.ndim != 2:
        raise ValueError("Aligned returns must be a two-dimensional matrix.")

    observation_count, asset_count = returns_matrix.shape
    if asset_count != len(tickers):
        raise ValueError("Return matrix column count must match the ticker universe.")

    if observation_count < MIN_REQUIRED_OBSERVATIONS:
        raise ValueError(
            "Optimization requires at least "
            f"{MIN_REQUIRED_OBSERVATIONS} aligned daily return observations."
        )

    if lookback_days_used != observation_count:
        raise ValueError("lookback_days_used must match the aligned return matrix row count.")

    ordered_current_weights = _build_ordered_weights(tickers, current_weights_by_ticker)
    ordered_sectors = _build_ordered_sectors(tickers, sector_by_ticker)

    expected_returns = returns_matrix.mean(axis=0) * ANNUALIZATION_FACTOR
    covariance_matrix = np.cov(returns_matrix, rowvar=False, ddof=1) * ANNUALIZATION_FACTOR
    covariance_matrix = np.atleast_2d(covariance_matrix)

    investable_weight = _compute_investable_weight(
        asset_count=asset_count,
        ordered_sectors=ordered_sectors,
        constraints=resolved_constraints,
    )

    optimal_weights = _solve_optimal_weights(
        model_name=normalized_model_name,
        expected_returns=expected_returns,
        covariance_matrix=covariance_matrix,
        ordered_sectors=ordered_sectors,
        investable_weight=investable_weight,
        constraints=resolved_constraints,
    )

    cash_weight = max(0.0, 1.0 - float(optimal_weights.sum()))
    optimal_weights = _clean_weights(optimal_weights)
    optimal_weight_sum = float(optimal_weights.sum())
    if optimal_weight_sum > 1.0 + 1e-6:
        raise ValueError("Optimization returned weights above the fully allocated limit.")

    cash_weight = max(0.0, 1.0 - optimal_weight_sum)
    current_weights = dict(zip(tickers, ordered_current_weights, strict=True))
    optimal_weights_by_ticker = dict(zip(tickers, optimal_weights.tolist(), strict=True))
    rebalance_gap_by_ticker = {
        ticker: optimal_weights_by_ticker[ticker] - current_weights[ticker] for ticker in tickers
    }

    current_sector_weights = _aggregate_sector_weights(current_weights, ordered_sectors)
    optimal_sector_weights = _aggregate_sector_weights(optimal_weights_by_ticker, ordered_sectors)

    expected_portfolio_return = float(optimal_weights @ expected_returns)
    variance = float(optimal_weights @ covariance_matrix @ optimal_weights)
    expected_portfolio_volatility = math.sqrt(max(variance, 0.0))
    expected_portfolio_sharpe = _compute_sharpe_ratio(
        expected_portfolio_return=expected_portfolio_return,
        expected_portfolio_volatility=expected_portfolio_volatility,
        risk_free_rate=resolved_constraints.risk_free_rate,
    )

    warning_flag = lookback_days_used < PREFERRED_LOOKBACK_DAYS
    warning_message = None
    if warning_flag:
        warning_message = (
            "Optimization ran with "
            f"{lookback_days_used} observations, below the preferred "
            f"{PREFERRED_LOOKBACK_DAYS}-day lookback."
        )

    return {
        "model_name": normalized_model_name,
        "lookback_days_used": lookback_days_used,
        "warning_flag": warning_flag,
        "warning_message": warning_message,
        "current_weights_by_ticker": current_weights,
        "optimal_weights_by_ticker": optimal_weights_by_ticker,
        "rebalance_gap_by_ticker": rebalance_gap_by_ticker,
        "sector_by_ticker": dict(zip(tickers, ordered_sectors, strict=True)),
        "current_sector_weights_by_name": current_sector_weights,
        "optimal_sector_weights_by_name": optimal_sector_weights,
        "cash_weight": cash_weight,
        "expected_portfolio_return": expected_portfolio_return,
        "expected_portfolio_volatility": expected_portfolio_volatility,
        "expected_portfolio_sharpe": expected_portfolio_sharpe,
    }


def _validate_constraints(constraints: OptimizationConstraints) -> None:
    """Validate user-supplied optimization constraints."""
    if not 0.0 <= constraints.min_cash_weight < 1.0:
        raise ValueError("min_cash_weight must be between 0.0 and 1.0 (exclusive of 1.0).")

    if not 0.0 < constraints.max_weight_per_asset <= 1.0:
        raise ValueError("max_weight_per_asset must be > 0.0 and <= 1.0.")

    if not 0.0 < constraints.max_weight_per_sector <= 1.0:
        raise ValueError("max_weight_per_sector must be > 0.0 and <= 1.0.")


def _build_ordered_weights(
    tickers: list[str],
    current_weights_by_ticker: dict[str, float],
) -> np.ndarray:
    """Return current weights aligned to ticker order."""
    missing = [ticker for ticker in tickers if ticker not in current_weights_by_ticker]
    if missing:
        raise ValueError(
            "Current weights are missing for ticker(s): " f"{', '.join(sorted(missing))}."
        )

    ordered_weights = np.asarray(
        [float(current_weights_by_ticker[ticker]) for ticker in tickers],
        dtype=float,
    )
    if np.any(ordered_weights < -1e-9):
        raise ValueError("Current weights must be non-negative.")

    weight_sum = float(ordered_weights.sum())
    if not math.isclose(weight_sum, 1.0, rel_tol=1e-6, abs_tol=1e-6):
        raise ValueError("Current weights must sum to 1.0 across the optimization universe.")

    return ordered_weights


def _build_ordered_sectors(
    tickers: list[str],
    sector_by_ticker: dict[str, str | None],
) -> list[str]:
    """Return ordered sector labels with missing values bucketed explicitly."""
    return [(sector_by_ticker.get(ticker) or "Unknown").strip() or "Unknown" for ticker in tickers]


def _compute_investable_weight(
    asset_count: int,
    ordered_sectors: list[str],
    constraints: OptimizationConstraints,
) -> float:
    """Compute the maximum feasible risky allocation under linear caps."""
    weights = cp.Variable(asset_count)
    sector_constraints = _build_sector_constraints(
        weights=weights,
        ordered_sectors=ordered_sectors,
        max_weight_per_sector=constraints.max_weight_per_sector,
    )

    target_risky_weight = 1.0 - constraints.min_cash_weight
    problem = cp.Problem(
        cp.Maximize(cp.sum(weights)),
        [
            weights >= 0,
            weights <= constraints.max_weight_per_asset,
            cp.sum(weights) <= target_risky_weight,
            *sector_constraints,
        ],
    )
    _solve_problem(problem)

    if weights.value is None:
        raise ValueError("Unable to determine a feasible risky allocation under the constraints.")

    investable_weight = float(np.sum(np.asarray(weights.value, dtype=float)))
    if investable_weight <= 1e-8:
        raise ValueError("Constraints do not allow any risky asset allocation.")

    return investable_weight


def _solve_optimal_weights(
    model_name: str,
    expected_returns: np.ndarray,
    covariance_matrix: np.ndarray,
    ordered_sectors: list[str],
    investable_weight: float,
    constraints: OptimizationConstraints,
) -> np.ndarray:
    """Solve the selected V1 optimization model."""
    asset_count = len(expected_returns)
    covariance_expression = cp.psd_wrap(covariance_matrix)

    if model_name == "min_variance":
        weights = cp.Variable(asset_count)
        sector_constraints = _build_sector_constraints(
            weights=weights,
            ordered_sectors=ordered_sectors,
            max_weight_per_sector=constraints.max_weight_per_sector,
        )
        problem = cp.Problem(
            cp.Minimize(cp.quad_form(weights, covariance_expression)),
            [
                weights >= 0,
                weights <= constraints.max_weight_per_asset,
                cp.sum(weights) == investable_weight,
                *sector_constraints,
            ],
        )
        _solve_problem(problem)
        if weights.value is None:
            raise ValueError("Minimum variance optimization did not return a solution.")
        return np.asarray(weights.value, dtype=float)

    excess_returns = expected_returns - constraints.risk_free_rate
    if float(np.max(excess_returns)) <= 0.0:
        raise ValueError(
            "Maximum Sharpe optimization requires at least one asset with expected return "
            "above the supplied risk-free rate."
        )

    scaled_weights = cp.Variable(asset_count)
    scale = cp.Variable(nonneg=True)
    sector_constraints = _build_sector_constraints(
        weights=scaled_weights,
        ordered_sectors=ordered_sectors,
        max_weight_per_sector=constraints.max_weight_per_sector,
        scale=scale,
    )
    problem = cp.Problem(
        cp.Minimize(cp.quad_form(scaled_weights, covariance_expression)),
        [
            scaled_weights >= 0,
            scaled_weights <= constraints.max_weight_per_asset * scale,
            cp.sum(scaled_weights) == investable_weight * scale,
            excess_returns @ scaled_weights == 1.0,
            scale >= 1e-8,
            *sector_constraints,
        ],
    )
    _solve_problem(problem)

    if scaled_weights.value is None or scale.value is None:
        raise ValueError("Maximum Sharpe optimization did not return a solution.")

    scale_value = float(scale.value)
    if scale_value <= 0.0:
        raise ValueError("Maximum Sharpe optimization returned a non-positive scaling factor.")

    return np.asarray(scaled_weights.value, dtype=float) / scale_value


def _build_sector_constraints(
    weights: cp.Variable,
    ordered_sectors: list[str],
    max_weight_per_sector: float,
    scale: cp.Variable | None = None,
) -> list[cp.Constraint]:
    """Build sector exposure constraints for the optimization variables."""
    sector_constraints: list[cp.Constraint] = []
    sector_names = sorted(set(ordered_sectors))
    scaling_term: float | cp.Expression = 1.0 if scale is None else scale

    for sector_name in sector_names:
        sector_indices = [index for index, sector in enumerate(ordered_sectors) if sector == sector_name]
        sector_constraints.append(cp.sum(weights[sector_indices]) <= max_weight_per_sector * scaling_term)

    return sector_constraints


def _solve_problem(problem: cp.Problem) -> None:
    """Solve a cvxpy problem using an installed deterministic solver."""
    installed_solvers = set(cp.installed_solvers())
    last_error: Exception | None = None

    for solver_name in ["OSQP", "CLARABEL", "SCS"]:
        if solver_name not in installed_solvers:
            continue
        try:
            problem.solve(solver=solver_name, verbose=False)
        except cp.SolverError as exc:
            last_error = exc
            continue

        if problem.status in {cp.OPTIMAL, cp.OPTIMAL_INACCURATE}:
            return

    if problem.status not in {cp.OPTIMAL, cp.OPTIMAL_INACCURATE}:
        if last_error is not None:
            raise ValueError(f"Optimization failed to solve: {last_error}") from last_error
        raise ValueError(f"Optimization failed with status: {problem.status}")


def _clean_weights(raw_weights: np.ndarray) -> np.ndarray:
    """Clamp numerical noise and re-normalize small floating point drift."""
    cleaned = np.asarray(raw_weights, dtype=float).copy()
    cleaned[np.abs(cleaned) < 1e-8] = 0.0
    cleaned[cleaned < 0.0] = 0.0
    return cleaned


def _aggregate_sector_weights(
    weights_by_ticker: dict[str, float],
    ordered_sectors: list[str],
) -> dict[str, float]:
    """Aggregate ticker weights into sector totals."""
    aggregated: dict[str, float] = {}
    for ticker, sector in zip(weights_by_ticker.keys(), ordered_sectors, strict=True):
        aggregated[sector] = aggregated.get(sector, 0.0) + float(weights_by_ticker[ticker])
    return dict(sorted(aggregated.items(), key=lambda item: item[0]))


def _compute_sharpe_ratio(
    expected_portfolio_return: float,
    expected_portfolio_volatility: float,
    risk_free_rate: float,
) -> float:
    """Compute the ex-ante Sharpe ratio from annualized return and volatility."""
    excess_return = expected_portfolio_return - risk_free_rate
    if expected_portfolio_volatility <= 0.0:
        return math.inf if excess_return > 0.0 else 0.0
    return excess_return / expected_portfolio_volatility
