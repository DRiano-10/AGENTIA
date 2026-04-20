from __future__ import annotations

import math
import statistics


TRADING_DAYS_PER_YEAR = 252


def compute_daily_volatility(return_values: list[float]) -> float | None:
    """Compute sample daily volatility."""
    if len(return_values) < 2:
        return None
    return statistics.stdev(return_values)


def compute_annualized_volatility(return_values: list[float]) -> float | None:
    """Compute annualized volatility from daily returns."""
    daily_volatility = compute_daily_volatility(return_values)
    if daily_volatility is None:
        return None
    return daily_volatility * math.sqrt(TRADING_DAYS_PER_YEAR)


def build_drawdown_series(
    value_index: list[dict[str, float | str]],
) -> list[dict[str, float | str]]:
    """Build drawdown series from a normalized value index."""
    if not value_index:
        return []

    peak = float(value_index[0]["value"])
    drawdowns: list[dict[str, float | str]] = []

    for row in value_index:
        value = float(row["value"])
        peak = max(peak, value)
        drawdown = (value / peak) - 1.0

        drawdowns.append(
            {
                "price_date": str(row["price_date"]),
                "drawdown": drawdown,
            }
        )

    return drawdowns


def compute_max_drawdown(value_index: list[dict[str, float | str]]) -> float | None:
    """Compute maximum drawdown from a normalized value index."""
    drawdown_series = build_drawdown_series(value_index)
    if not drawdown_series:
        return None
    return min(float(row["drawdown"]) for row in drawdown_series)