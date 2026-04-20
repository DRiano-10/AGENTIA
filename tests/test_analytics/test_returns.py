from __future__ import annotations

from app.analytics.returns import build_return_series, compute_cumulative_return


def test_build_return_series() -> None:
    history = [
        {"price_date": "2026-01-01", "adjusted_close_price": 100.0, "close_price": 100.0},
        {"price_date": "2026-01-02", "adjusted_close_price": 110.0, "close_price": 110.0},
        {"price_date": "2026-01-03", "adjusted_close_price": 121.0, "close_price": 121.0},
    ]

    series = build_return_series(history)

    assert len(series) == 2
    assert series[0]["price_date"] == "2026-01-02"
    assert round(float(series[0]["return"]), 6) == 0.10
    assert round(float(series[1]["return"]), 6) == 0.10


def test_compute_cumulative_return() -> None:
    returns = [0.10, 0.10]
    result = compute_cumulative_return(returns)
    assert round(result, 6) == 0.21