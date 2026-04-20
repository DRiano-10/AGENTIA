from __future__ import annotations

from app.analytics.risk import build_drawdown_series, compute_max_drawdown


def test_build_drawdown_series_and_max_drawdown() -> None:
    value_index = [
        {"price_date": "2026-01-01", "value": 100.0},
        {"price_date": "2026-01-02", "value": 110.0},
        {"price_date": "2026-01-03", "value": 99.0},
        {"price_date": "2026-01-04", "value": 120.0},
    ]

    drawdowns = build_drawdown_series(value_index)
    max_drawdown = compute_max_drawdown(value_index)

    assert len(drawdowns) == 4
    assert round(float(drawdowns[2]["drawdown"]), 6) == -0.10
    assert round(float(max_drawdown), 6) == -0.10