from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import pandas as pd
import yfinance as yf


BENCHMARK_TICKERS = {"SPY", "QQQ"}


@dataclass(frozen=True)
class PriceHistoryRow:
    """Normalized daily price history row."""

    ticker: str
    price_date: str
    open_price: float | None
    high_price: float | None
    low_price: float | None
    close_price: float
    adjusted_close_price: float | None
    volume: float | None
    dividend_amount: float | None
    split_coefficient: float | None


@dataclass(frozen=True)
class AssetMetadataRecord:
    """Normalized asset metadata record."""

    ticker: str
    company_name: str | None
    asset_type: str
    exchange: str | None
    currency: str | None
    sector: str | None
    industry: str | None
    country: str | None
    is_supported_v1: int
    source: str = "yahoo"


class YahooPriceProvider:
    """Yahoo Finance provider for daily prices and basic metadata."""

    source_name = "yahoo"

    def fetch_price_history(
        self,
        ticker: str,
        start_date: date | str,
        end_date: date | str | None = None,
    ) -> list[PriceHistoryRow]:
        """Fetch daily price history and return canonical rows."""
        normalized_ticker = ticker.strip().upper()

        dataframe = yf.download(
            normalized_ticker,
            start=str(start_date),
            end=str(end_date) if end_date else None,
            progress=False,
            auto_adjust=False,
            actions=True,
            threads=False,
        )

        return self.normalize_history_dataframe(normalized_ticker, dataframe)

    def fetch_asset_metadata(self, ticker: str) -> AssetMetadataRecord:
        """Fetch basic asset metadata for a ticker."""
        normalized_ticker = ticker.strip().upper()
        ticker_obj = yf.Ticker(normalized_ticker)

        info: dict[str, Any] = {}
        try:
            info = ticker_obj.info or {}
        except Exception:
            info = {}

        return self.normalize_metadata_dict(normalized_ticker, info)

    @staticmethod
    def normalize_history_dataframe(
        ticker: str,
        dataframe: pd.DataFrame,
    ) -> list[PriceHistoryRow]:
        """Normalize a Yahoo history dataframe into canonical rows."""
        if dataframe.empty:
            return []

        working = dataframe.copy()

        if isinstance(working.columns, pd.MultiIndex):
            working.columns = working.columns.get_level_values(0)

        working = working.rename(
            columns={
                "Open": "open_price",
                "High": "high_price",
                "Low": "low_price",
                "Close": "close_price",
                "Adj Close": "adjusted_close_price",
                "Volume": "volume",
                "Dividends": "dividend_amount",
                "Stock Splits": "split_coefficient",
            }
        )

        rows: list[PriceHistoryRow] = []

        for index, row in working.iterrows():
            close_price = row.get("close_price")
            if pd.isna(close_price) or close_price is None or float(close_price) <= 0:
                continue

            price_date = pd.Timestamp(index).strftime("%Y-%m-%d")

            rows.append(
                PriceHistoryRow(
                    ticker=ticker,
                    price_date=price_date,
                    open_price=_to_optional_float(row.get("open_price")),
                    high_price=_to_optional_float(row.get("high_price")),
                    low_price=_to_optional_float(row.get("low_price")),
                    close_price=float(close_price),
                    adjusted_close_price=_to_optional_float(row.get("adjusted_close_price")),
                    volume=_to_optional_float(row.get("volume")),
                    dividend_amount=_to_optional_float(row.get("dividend_amount")),
                    split_coefficient=_to_optional_float(row.get("split_coefficient")),
                )
            )

        return rows

    @staticmethod
    def normalize_metadata_dict(
        ticker: str,
        info: dict[str, Any],
    ) -> AssetMetadataRecord:
        """Normalize Yahoo metadata into the canonical application model."""
        asset_type = "benchmark_etf" if ticker in BENCHMARK_TICKERS else "stock"

        company_name = _clean_optional_string(
            info.get("shortName")
            or info.get("longName")
            or info.get("displayName")
            or ticker
        )
        exchange = _clean_optional_string(info.get("exchange"))
        currency = _clean_optional_string(info.get("currency")) or "USD"
        sector = _clean_optional_string(info.get("sector"))
        industry = _clean_optional_string(info.get("industry"))
        country = _clean_optional_string(info.get("country"))

        is_supported_v1 = 1 if asset_type in {"stock", "benchmark_etf"} else 0

        return AssetMetadataRecord(
            ticker=ticker,
            company_name=company_name,
            asset_type=asset_type,
            exchange=exchange,
            currency=currency,
            sector=sector,
            industry=industry,
            country=country,
            is_supported_v1=is_supported_v1,
        )


def _to_optional_float(value: Any) -> float | None:
    """Convert a possible numeric value to float, preserving missing values as None."""
    if value is None or pd.isna(value):
        return None
    return float(value)


def _clean_optional_string(value: Any) -> str | None:
    """Normalize text values and convert blanks to None."""
    if value is None:
        return None
    normalized = str(value).strip()
    return normalized or None