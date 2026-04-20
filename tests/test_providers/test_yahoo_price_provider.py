from __future__ import annotations

import pandas as pd

from app.providers.yahoo_price_provider import YahooPriceProvider


def test_normalize_history_dataframe_returns_canonical_rows() -> None:
    dataframe = pd.DataFrame(
        {
            "Open": [100.0, 102.0],
            "High": [101.0, 103.0],
            "Low": [99.0, 101.0],
            "Close": [100.5, 102.5],
            "Adj Close": [100.4, 102.4],
            "Volume": [1_000_000, 1_200_000],
            "Dividends": [0.0, 0.0],
            "Stock Splits": [0.0, 0.0],
        },
        index=pd.to_datetime(["2026-01-02", "2026-01-03"]),
    )

    rows = YahooPriceProvider.normalize_history_dataframe("AAPL", dataframe)

    assert len(rows) == 2
    assert rows[0].ticker == "AAPL"
    assert rows[0].price_date == "2026-01-02"
    assert rows[0].close_price == 100.5
    assert rows[1].adjusted_close_price == 102.4


def test_normalize_metadata_dict_assigns_benchmark_asset_type() -> None:
    record = YahooPriceProvider.normalize_metadata_dict(
        "SPY",
        {
            "shortName": "SPDR S&P 500 ETF Trust",
            "exchange": "NYSEArca",
            "currency": "USD",
            "country": "United States",
        },
    )

    assert record.ticker == "SPY"
    assert record.asset_type == "benchmark_etf"
    assert record.currency == "USD"
    assert record.is_supported_v1 == 1