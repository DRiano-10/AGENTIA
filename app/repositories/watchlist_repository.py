from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.repositories.db import get_connection


@dataclass(frozen=True)
class WatchlistItem:
    """Canonical watchlist item model for V1."""

    ticker: str
    priority: int | None = None
    thesis_note: str | None = None
    is_active: int = 1


def _normalize_ticker(ticker: str) -> str:
    """Normalize and validate a canonical ticker symbol."""
    normalized = ticker.strip().upper()
    if not normalized:
        raise ValueError("Ticker is required.")
    return normalized


def _normalize_priority(priority: int | None) -> int | None:
    """Validate an optional positive integer priority."""
    if priority is None:
        return None
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise ValueError("Priority must be a positive integer when provided.")
    if priority <= 0:
        raise ValueError("Priority must be a positive integer when provided.")
    return priority


def _normalize_is_active(is_active: int) -> int:
    """Validate the persisted active flag for a watchlist item."""
    if is_active not in (0, 1):
        raise ValueError("is_active must be 0 or 1.")
    return is_active


class WatchlistRepository:
    """Repository for watchlist item persistence and retrieval."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    def upsert_item(self, item: WatchlistItem) -> None:
        """Insert or update a watchlist item by ticker."""
        ticker = _normalize_ticker(item.ticker)
        priority = _normalize_priority(item.priority)
        thesis_note = (item.thesis_note or "").strip() or None
        is_active = _normalize_is_active(item.is_active)
        timestamp = datetime.now().isoformat(timespec="seconds")

        query = """
        INSERT INTO watchlist_items (
            ticker,
            priority,
            thesis_note,
            is_active,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticker) DO UPDATE SET
            priority = excluded.priority,
            thesis_note = excluded.thesis_note,
            is_active = excluded.is_active,
            updated_at = excluded.updated_at;
        """

        with get_connection(self.db_path) as connection:
            connection.execute(
                query,
                (
                    ticker,
                    priority,
                    thesis_note,
                    is_active,
                    timestamp,
                    timestamp,
                ),
            )
            connection.commit()

    def list_active_items(self) -> list[WatchlistItem]:
        """Return all active watchlist items ordered for display."""
        query = """
        SELECT
            ticker,
            priority,
            thesis_note,
            is_active
        FROM watchlist_items
        WHERE is_active = 1
        ORDER BY priority IS NULL ASC, priority ASC, ticker ASC;
        """

        with get_connection(self.db_path) as connection:
            rows = connection.execute(query).fetchall()

        return [
            WatchlistItem(
                ticker=row["ticker"],
                priority=row["priority"],
                thesis_note=row["thesis_note"],
                is_active=row["is_active"],
            )
            for row in rows
        ]

    def deactivate_item(self, ticker: str) -> None:
        """Deactivate an existing watchlist item by ticker."""
        normalized_ticker = _normalize_ticker(ticker)
        timestamp = datetime.now().isoformat(timespec="seconds")

        query = """
        UPDATE watchlist_items
        SET is_active = 0,
            updated_at = ?
        WHERE ticker = ?;
        """

        with get_connection(self.db_path) as connection:
            connection.execute(query, (timestamp, normalized_ticker))
            connection.commit()
