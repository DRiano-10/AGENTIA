from __future__ import annotations

from dataclasses import dataclass

from app.analytics.exposure import (
    compute_position_market_values,
    compute_sector_exposure,
    compute_weights,
)


@dataclass(frozen=True)
class DummyPosition:
    ticker: str
    shares: float


def test_compute_position_values_weights_and_sector_exposure() -> None:
    positions = [
        DummyPosition(ticker="AAPL", shares=10),
        DummyPosition(ticker="MSFT", shares=5),
    ]
    latest_prices = {"AAPL": 100.0, "MSFT": 200.0}

    market_values = compute_position_market_values(positions, latest_prices)
    weights = compute_weights(market_values)
    sector_exposure = compute_sector_exposure(
        weights,
        {"AAPL": "Technology", "MSFT": "Technology"},
    )

    assert len(market_values) == 2
    assert round(weights["AAPL"], 6) == 0.5
    assert round(weights["MSFT"], 6) == 0.5
    assert round(sector_exposure["Technology"], 6) == 1.0