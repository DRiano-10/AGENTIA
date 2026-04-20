from __future__ import annotations
from pathlib import Path

from app.providers import AssetMetadataRecord, PriceHistoryRow
from app.repositories.metadata_repository import MetadataRepository
from app.repositories.portfolio_repository import PortfolioPosition, PortfolioRepository
from app.repositories.prices_repository import PricesRepository
from app.services.portfolio_analytics_service import PortfolioAnalyticsService


def test_portfolio_analytics_service_build_summary(initialized_db_path: Path) -> None:
    metadata_repository = MetadataRepository(db_path=initialized_db_path)
    portfolio_repository = PortfolioRepository(db_path=initialized_db_path)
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
    metadata_repository.upsert_metadata(
        AssetMetadataRecord(
            ticker="SPY",
            company_name="SPDR S&P 500 ETF Trust",
            asset_type="benchmark_etf",
            exchange="NYSEArca",
            currency="USD",
            sector=None,
            industry=None,
            country="United States",
            is_supported_v1=1,
        )
    )

    portfolio_repository.upsert_position(
        PortfolioPosition(ticker="AAPL", shares=10, cost_basis_per_share=180.0)
    )
    portfolio_repository.upsert_position(
        PortfolioPosition(ticker="MSFT", shares=5, cost_basis_per_share=400.0)
    )

    prices_repository.upsert_prices(
        [
            PriceHistoryRow("AAPL", "2026-01-01", 100, 101, 99, 100, 100, 1000, 0, 0),
            PriceHistoryRow("AAPL", "2026-01-02", 110, 111, 109, 110, 110, 1000, 0, 0),
            PriceHistoryRow("AAPL", "2026-01-03", 121, 122, 120, 121, 121, 1000, 0, 0),
            PriceHistoryRow("MSFT", "2026-01-01", 200, 201, 199, 200, 200, 1000, 0, 0),
            PriceHistoryRow("MSFT", "2026-01-02", 210, 211, 209, 210, 210, 1000, 0, 0),
            PriceHistoryRow("MSFT", "2026-01-03", 220.5, 221, 220, 220.5, 220.5, 1000, 0, 0),
            PriceHistoryRow("SPY", "2026-01-01", 300, 301, 299, 300, 300, 1000, 0, 0),
            PriceHistoryRow("SPY", "2026-01-02", 315, 316, 314, 315, 315, 1000, 0, 0),
            PriceHistoryRow("SPY", "2026-01-03", 330.75, 331, 330, 330.75, 330.75, 1000, 0, 0),
        ]
    )

    service = PortfolioAnalyticsService()
    service.portfolio_repository = PortfolioRepository(db_path=initialized_db_path)
    service.prices_repository = PricesRepository(db_path=initialized_db_path)
    service.metadata_repository = MetadataRepository(db_path=initialized_db_path)

    summary = service.build_summary(benchmark_ticker="SPY")

    assert summary["positions_count"] == 2
    assert summary["benchmark_ticker"] == "SPY"
    assert "AAPL" in summary["weights_by_ticker"]
    assert "MSFT" in summary["weights_by_ticker"]
    assert round(sum(summary["weights_by_ticker"].values()), 6) == 1.0
    assert "Technology" in summary["sector_exposure"]
    assert summary["portfolio_cumulative_return"] is not None
    assert summary["benchmark_cumulative_return"] is not None
