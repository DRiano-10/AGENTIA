from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.repositories.db import get_connection


@dataclass(frozen=True)
class PortfolioPosition:
    """Canonical portfolio position model for V1."""

    ticker: str
    shares: float
    cost_basis_per_share: float | None = None
    target_weight: float | None = None
    notes: str | None = None
    is_active: int = 1


class PortfolioRepository:
    """Repository for portfolio position persistence and retrieval."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    def upsert_position(self, position: PortfolioPosition) -> None:
        """Insert or update a portfolio position by ticker."""
        timestamp = datetime.now().isoformat(timespec="seconds")

        query = """
        INSERT INTO portfolio_positions (
            ticker,
            shares,
            cost_basis_per_share,
            target_weight,
            current_weight_override,
            sector_override,
            notes,
            is_active,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, NULL, NULL, ?, ?, ?, ?)
        ON CONFLICT(ticker) DO UPDATE SET
            shares = excluded.shares,
            cost_basis_per_share = excluded.cost_basis_per_share,
            target_weight = excluded.target_weight,
            notes = excluded.notes,
            is_active = excluded.is_active,
            updated_at = excluded.updated_at;
        """

        with get_connection(self.db_path) as connection:
            connection.execute(
                query,
                (
                    position.ticker,
                    position.shares,
                    position.cost_basis_per_share,
                    position.target_weight,
                    position.notes,
                    position.is_active,
                    timestamp,
                    timestamp,
                ),
            )
            connection.commit()

    def list_active_positions(self) -> list[PortfolioPosition]:
        """Return all active portfolio positions ordered by ticker."""
        query = """
        SELECT
            ticker,
            shares,
            cost_basis_per_share,
            target_weight,
            notes,
            is_active
        FROM portfolio_positions
        WHERE is_active = 1
        ORDER BY ticker;
        """

        with get_connection(self.db_path) as connection:
            rows = connection.execute(query).fetchall()

        return [
            PortfolioPosition(
                ticker=row["ticker"],
                shares=row["shares"],
                cost_basis_per_share=row["cost_basis_per_share"],
                target_weight=row["target_weight"],
                notes=row["notes"],
                is_active=row["is_active"],
            )
            for row in rows
        ]

    def deactivate_position(self, ticker: str) -> None:
        """Deactivate an existing portfolio position by ticker."""
        normalized_ticker = ticker.strip().upper()
        timestamp = datetime.now().isoformat(timespec="seconds")

        query = """
        UPDATE portfolio_positions
        SET is_active = 0,
            updated_at = ?
        WHERE ticker = ?;
        """

        with get_connection(self.db_path) as connection:
            connection.execute(query, (timestamp, normalized_ticker))
            connection.commit()