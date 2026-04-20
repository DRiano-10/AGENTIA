from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.providers import AssetMetadataRecord
from app.repositories.db import get_connection


def current_timestamp() -> str:
    """Return a UTC timestamp formatted for SQLite text storage."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


class MetadataRepository:
    """Repository for asset metadata persistence and retrieval."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    def upsert_metadata(self, record: AssetMetadataRecord) -> None:
        """Insert or update asset metadata by ticker."""
        now = current_timestamp()

        query = """
        INSERT INTO asset_metadata (
            ticker,
            company_name,
            asset_type,
            exchange,
            currency,
            sector,
            industry,
            country,
            is_supported_v1,
            source,
            last_updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticker) DO UPDATE SET
            company_name = excluded.company_name,
            asset_type = excluded.asset_type,
            exchange = excluded.exchange,
            currency = excluded.currency,
            sector = excluded.sector,
            industry = excluded.industry,
            country = excluded.country,
            is_supported_v1 = excluded.is_supported_v1,
            source = excluded.source,
            last_updated_at = excluded.last_updated_at
        """

        with get_connection(self.db_path) as connection:
            connection.execute(
                query,
                (
                    record.ticker,
                    record.company_name,
                    record.asset_type,
                    record.exchange,
                    record.currency,
                    record.sector,
                    record.industry,
                    record.country,
                    record.is_supported_v1,
                    record.source,
                    now,
                ),
            )
            connection.commit()

    def get_metadata_by_tickers(self, tickers: list[str]) -> dict[str, dict[str, Any]]:
        """Return metadata rows keyed by ticker."""
        normalized = sorted({ticker.strip().upper() for ticker in tickers if ticker.strip()})
        if not normalized:
            return {}

        placeholders = ",".join("?" for _ in normalized)
        query = f"""
        SELECT
            ticker,
            company_name,
            asset_type,
            exchange,
            currency,
            sector,
            industry,
            country,
            is_supported_v1,
            source,
            last_updated_at
        FROM asset_metadata
        WHERE ticker IN ({placeholders})
        """

        with get_connection(self.db_path) as connection:
            rows = connection.execute(query, normalized).fetchall()

        return {str(row["ticker"]): dict(row) for row in rows}