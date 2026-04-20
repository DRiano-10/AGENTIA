from __future__ import annotations

from typing import Any


def extract_latest_price(price_history: list[dict[str, Any]]) -> float | None:
    """Extract latest preferred price from stored price history."""
    if not price_history:
        return None

    last_row = price_history[-1]
    adjusted = last_row.get("adjusted_close_price")
    close = last_row.get("close_price")

    if adjusted is not None:
        return float(adjusted)
    if close is not None:
        return float(close)
    return None


def compute_position_market_values(
    positions: list[Any],
    latest_prices_by_ticker: dict[str, float],
) -> list[dict[str, float | str]]:
    """Compute market value per position using latest available prices."""
    rows: list[dict[str, float | str]] = []

    for position in positions:
        ticker = position.ticker
        latest_price = latest_prices_by_ticker.get(ticker)
        if latest_price is None:
            continue

        market_value = float(position.shares) * float(latest_price)
        rows.append(
            {
                "ticker": ticker,
                "shares": float(position.shares),
                "latest_price": float(latest_price),
                "market_value": market_value,
            }
        )

    return rows


def compute_weights(position_market_values: list[dict[str, float | str]]) -> dict[str, float]:
    """Compute current portfolio weights from market values."""
    total_market_value = sum(float(row["market_value"]) for row in position_market_values)
    if total_market_value <= 0:
        return {}

    return {
        str(row["ticker"]): float(row["market_value"]) / total_market_value
        for row in position_market_values
    }


def compute_sector_exposure(
    weights_by_ticker: dict[str, float],
    sector_by_ticker: dict[str, str | None],
) -> dict[str, float]:
    """Aggregate ticker weights into sector exposure."""
    exposures: dict[str, float] = {}

    for ticker, weight in weights_by_ticker.items():
        sector = sector_by_ticker.get(ticker) or "Unknown"
        exposures[sector] = exposures.get(sector, 0.0) + weight

    return dict(sorted(exposures.items(), key=lambda item: item[0]))