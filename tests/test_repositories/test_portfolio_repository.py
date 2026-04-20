from __future__ import annotations

from pathlib import Path

from app.repositories.portfolio_repository import PortfolioPosition, PortfolioRepository

def test_upsert_and_list_active_positions(initialized_db_path: Path) -> None:
    repository = PortfolioRepository(initialized_db_path)

    repository.upsert_position(
        PortfolioPosition(
            ticker="AAPL",
            shares=10,
            cost_basis_per_share=180.0,
            target_weight=0.25,
            notes="Core position",
        )
    )

    positions = repository.list_active_positions()

    assert len(positions) == 1
    assert positions[0].ticker == "AAPL"
    assert positions[0].shares == 10
    assert positions[0].cost_basis_per_share == 180.0
    assert positions[0].target_weight == 0.25
    assert positions[0].notes == "Core position"


def test_upsert_updates_existing_position(initialized_db_path: Path) -> None:
    repository = PortfolioRepository(initialized_db_path)

    repository.upsert_position(
        PortfolioPosition(
            ticker="MSFT",
            shares=5,
            cost_basis_per_share=400.0,
            target_weight=0.20,
        )
    )

    repository.upsert_position(
        PortfolioPosition(
            ticker="MSFT",
            shares=8,
            cost_basis_per_share=410.0,
            target_weight=0.30,
            notes="Updated position",
        )
    )

    positions = repository.list_active_positions()

    assert len(positions) == 1
    assert positions[0].ticker == "MSFT"
    assert positions[0].shares == 8
    assert positions[0].cost_basis_per_share == 410.0
    assert positions[0].target_weight == 0.30
    assert positions[0].notes == "Updated position"


def test_deactivate_position(initialized_db_path: Path) -> None:
    repository = PortfolioRepository(initialized_db_path)

    repository.upsert_position(
        PortfolioPosition(
            ticker="NVDA",
            shares=3,
            cost_basis_per_share=900.0,
        )
    )

    repository.deactivate_position("NVDA")

    positions = repository.list_active_positions()

    assert positions == []
