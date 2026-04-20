from __future__ import annotations

from typing import Any


def get_preferred_price(price_row: dict[str, Any]) -> float | None:
    """Return adjusted close when available, otherwise close price."""
    adjusted = price_row.get("adjusted_close_price")
    close = price_row.get("close_price")

    if adjusted is not None:
        return float(adjusted)
    if close is not None:
        return float(close)
    return None


def build_return_series(price_history: list[dict[str, Any]]) -> list[dict[str, float | str]]:
    """Build a daily simple return series from ordered price history."""
    if not price_history:
        return []

    returns: list[dict[str, float | str]] = []
    previous_price: float | None = None

    for row in price_history:
        current_price = get_preferred_price(row)
        if current_price is None or current_price <= 0:
            continue

        if previous_price is not None and previous_price > 0:
            daily_return = (current_price / previous_price) - 1.0
            returns.append(
                {
                    "price_date": str(row["price_date"]),
                    "return": daily_return,
                }
            )

        previous_price = current_price

    return returns


def compute_cumulative_return(return_values: list[float]) -> float:
    """Compute compounded cumulative return from a sequence of daily returns."""
    cumulative = 1.0
    for value in return_values:
        cumulative *= 1.0 + value
    return cumulative - 1.0


def build_value_index(
    return_series: list[dict[str, float | str]],
    base_value: float = 100.0,
) -> list[dict[str, float | str]]:
    """Build a normalized value index from a return series."""
    value = base_value
    index_series: list[dict[str, float | str]] = []

    for row in return_series:
        value *= 1.0 + float(row["return"])
        index_series.append(
            {
                "price_date": str(row["price_date"]),
                "value": value,
            }
        )

    return index_series


def align_return_series_by_date(
    series_by_ticker: dict[str, list[dict[str, float | str]]],
) -> list[dict[str, Any]]:
    """Inner-join multiple return series on common dates."""
    if not series_by_ticker:
        return []

    date_maps = {
        ticker: {str(row["price_date"]): float(row["return"]) for row in series}
        for ticker, series in series_by_ticker.items()
    }

    common_dates: set[str] | None = None
    for date_map in date_maps.values():
        current_dates = set(date_map.keys())
        common_dates = current_dates if common_dates is None else common_dates & current_dates

    if not common_dates:
        return []

    aligned_rows: list[dict[str, Any]] = []
    for price_date in sorted(common_dates):
        row: dict[str, Any] = {"price_date": price_date}
        for ticker, date_map in date_maps.items():
            row[ticker] = date_map[price_date]
        aligned_rows.append(row)

    return aligned_rows


def compute_weighted_portfolio_returns(
    aligned_returns: list[dict[str, Any]],
    weights_by_ticker: dict[str, float],
) -> list[dict[str, float | str]]:
    """Compute weighted portfolio daily returns from aligned ticker returns."""
    portfolio_returns: list[dict[str, float | str]] = []

    for row in aligned_returns:
        portfolio_return = 0.0
        for ticker, weight in weights_by_ticker.items():
            portfolio_return += weight * float(row[ticker])

        portfolio_returns.append(
            {
                "price_date": str(row["price_date"]),
                "return": portfolio_return,
            }
        )

    return portfolio_returns