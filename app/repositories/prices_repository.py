from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.providers import PriceHistoryRow
from app.repositories.db import get_connection


def current_timestamp() -> str:
    """Return a UTC timestamp formatted for SQLite text storage."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


class PricesRepository:
    """Repository for daily price history persistence and retrieval."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    def upsert_prices(self, records: list[PriceHistoryRow]) -> int:
        """Insert or update daily price rows."""
        if not records:
            return 0

        now = current_timestamp()

        query = """
        INSERT INTO prices_daily (
            ticker,
            price_date,
            open_price,
            high_price,
            low_price,
            close_price,
            adjusted_close_price,
            volume,
            dividend_amount,
            split_coefficient,
            source,
            last_updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticker, price_date) DO UPDATE SET
            open_price = excluded.open_price,
            high_price = excluded.high_price,
            low_price = excluded.low_price,
            close_price = excluded.close_price,
            adjusted_close_price = excluded.adjusted_close_price,
            volume = excluded.volume,
            dividend_amount = excluded.dividend_amount,
            split_coefficient = excluded.split_coefficient,
            source = excluded.source,
            last_updated_at = excluded.last_updated_at
        """

        rows = [
            (
                record.ticker,
                record.price_date,
                record.open_price,
                record.high_price,
                record.low_price,
                record.close_price,
                record.adjusted_close_price,
                record.volume,
                record.dividend_amount,
                record.split_coefficient,
                "yahoo",
                now,
            )
            for record in records
        ]

        with get_connection(self.db_path) as connection:
            connection.executemany(query, rows)
            connection.commit()

        return len(rows)

    def get_price_history(
        self,
        ticker: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return stored daily price history for one ticker."""
        normalized_ticker = ticker.strip().upper()

        query = """
        SELECT
            ticker,
            price_date,
            open_price,
            high_price,
            low_price,
            close_price,
            adjusted_close_price,
            volume,
            dividend_amount,
            split_coefficient,
            source,
            last_updated_at
        FROM prices_daily
        WHERE ticker = ?
        """

        params: list[Any] = [normalized_ticker]

        if start_date:
            query += " AND price_date >= ?"
            params.append(start_date)

        if end_date:
            query += " AND price_date <= ?"
            params.append(end_date)

        query += " ORDER BY price_date ASC"

        with get_connection(self.db_path) as connection:
            rows = connection.execute(query, params).fetchall()

        return [dict(row) for row in rows]