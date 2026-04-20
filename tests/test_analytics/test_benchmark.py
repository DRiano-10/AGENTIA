from __future__ import annotations

from app.analytics.benchmark import compute_excess_return


def test_compute_excess_return() -> None:
    result = compute_excess_return(0.15, 0.10)
    assert round(result, 6) == 0.05