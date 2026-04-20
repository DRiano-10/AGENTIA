from __future__ import annotations
from pathlib import Path

from app.providers import AssetMetadataRecord, PriceHistoryRow
from app.repositories.metadata_repository import MetadataRepository
from app.repositories.prices_repository import PricesRepository


def test_prices_repository_upserts_and_reads_price_history(
    initialized_db_path: Path,
) -> None:
    metadata_repository = MetadataRepository(db_path=initialized_db_path)
    prices_repository = PricesRepository(db_path=initialized_db_path)

    metadata_repository.upsert_metadata(
        AssetMetadataRecord(
            ticker="AAPL",
            company_name="Apple Inc.",
            asset_type="stock",
            exchange="NASDAQ",
            currency="USD",
            sector="Technology",
            industry="Consumer Electronics",
            country="United States",
            is_supported_v1=1,
        )
    )

    inserted = prices_repository.upsert_prices(
        [
            PriceHistoryRow(
                ticker="AAPL",
                price_date="2026-01-02",
                open_price=100.0,
                high_price=101.0,
                low_price=99.0,
                close_price=100.5,
                adjusted_close_price=100.4,
                volume=1_000_000,
                dividend_amount=0.0,
                split_coefficient=0.0,
            ),
            PriceHistoryRow(
                ticker="AAPL",
                price_date="2026-01-03",
                open_price=102.0,
                high_price=103.0,
                low_price=101.0,
                close_price=102.5,
                adjusted_close_price=102.4,
                volume=1_200_000,
                dividend_amount=0.0,
                split_coefficient=0.0,
            ),
        ]
    )

    history = prices_repository.get_price_history("AAPL")

    assert inserted == 2
    assert len(history) == 2
    assert history[0]["ticker"] == "AAPL"
    assert history[0]["price_date"] == "2026-01-02"
    assert history[1]["close_price"] == 102.5


def test_prices_repository_updates_existing_row_on_conflict(
    initialized_db_path: Path,
) -> None:
    metadata_repository = MetadataRepository(db_path=initialized_db_path)
    prices_repository = PricesRepository(db_path=initialized_db_path)

    metadata_repository.upsert_metadata(
        AssetMetadataRecord(
            ticker="MSFT",
            company_name="Microsoft Corp.",
            asset_type="stock",
            exchange="NASDAQ",
            currency="USD",
            sector="Technology",
            industry="Software",
            country="United States",
            is_supported_v1=1,
        )
    )

    prices_repository.upsert_prices(
        [
            PriceHistoryRow(
                ticker="MSFT",
                price_date="2026-01-02",
                open_price=200.0,
                high_price=201.0,
                low_price=199.0,
                close_price=200.5,
                adjusted_close_price=200.4,
                volume=2_000_000,
                dividend_amount=0.0,
                split_coefficient=0.0,
            )
        ]
    )

    prices_repository.upsert_prices(
        [
            PriceHistoryRow(
                ticker="MSFT",
                price_date="2026-01-02",
                open_price=210.0,
                high_price=211.0,
                low_price=209.0,
                close_price=210.5,
                adjusted_close_price=210.4,
                volume=3_000_000,
                dividend_amount=0.0,
                split_coefficient=0.0,
            )
        ]
    )

    history = prices_repository.get_price_history("MSFT")

    assert len(history) == 1
    assert history[0]["close_price"] == 210.5
    assert history[0]["volume"] == 3_000_000
