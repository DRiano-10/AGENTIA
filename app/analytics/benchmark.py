from __future__ import annotations


def compute_excess_return(
    portfolio_cumulative_return: float,
    benchmark_cumulative_return: float,
) -> float:
    """Compute portfolio excess return over benchmark."""
    return portfolio_cumulative_return - benchmark_cumulative_return