from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from app.providers import AssetMetadataRecord, PriceHistoryRow
from app.repositories.metadata_repository import MetadataRepository
from app.repositories.portfolio_repository import PortfolioPosition, PortfolioRepository
from app.repositories.prices_repository import PricesRepository
from app.services.optimization_service import OptimizationService


def build_price_rows(
    ticker: str,
    start_price: float,
    daily_returns: list[float],
    start_date: date,
) -> list[PriceHistoryRow]:
    """Build deterministic daily price rows from a seeded return path."""
    rows: list[PriceHistoryRow] = []
    current_price = start_price
    current_date = start_date

    rows.append(
        PriceHistoryRow(
            ticker=ticker,
            price_date=current_date.strftime("%Y-%m-%d"),
            open_price=current_price,
            high_price=current_price,
            low_price=current_price,
            close_price=current_price,
            adjusted_close_price=current_price,
            volume=1_000_000,
            dividend_amount=0.0,
            split_coefficient=0.0,
        )
    )

    for daily_return in daily_returns:
        current_date += timedelta(days=1)
        current_price *= 1.0 + daily_return
        rows.append(
            PriceHistoryRow(
                ticker=ticker,
                price_date=current_date.strftime("%Y-%m-%d"),
                open_price=current_price,
                high_price=current_price,
                low_price=current_price,
                close_price=current_price,
                adjusted_close_price=current_price,
                volume=1_000_000,
                dividend_amount=0.0,
                split_coefficient=0.0,
            )
        )

    return rows


def build_return_pattern(observation_count: int, base_return: float, step: float) -> list[float]:
    """Build a deterministic return pattern for seeded service tests."""
    return [
        base_return + ((index % 5) - 2) * step
        for index in range(observation_count)
    ]


def seed_metadata(
    metadata_repository: MetadataRepository,
    records: list[AssetMetadataRecord],
) -> None:
    """Seed metadata records into the test database."""
    for record in records:
        metadata_repository.upsert_metadata(record)


def seed_positions(
    portfolio_repository: PortfolioRepository,
    positions: list[PortfolioPosition],
) -> None:
    """Seed portfolio positions into the test database."""
    for position in positions:
        portfolio_repository.upsert_position(position)


def seed_prices(
    prices_repository: PricesRepository,
    price_rows: list[PriceHistoryRow],
) -> None:
    """Seed daily price history rows into the test database."""
    prices_repository.upsert_prices(price_rows)


def test_optimization_service_builds_valid_result(initialized_db_path: Path) -> None:
    metadata_repository = MetadataRepository(db_path=initialized_db_path)
    portfolio_repository = PortfolioRepository(db_path=initialized_db_path)
    prices_repository = PricesRepository(db_path=initialized_db_path)

    seed_metadata(
        metadata_repository,
        [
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
            ),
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
            ),
            AssetMetadataRecord(
                ticker="XOM",
                company_name="Exxon Mobil Corp.",
                asset_type="stock",
                exchange="NYSE",
                currency="USD",
                sector="Energy",
                industry="Oil & Gas Integrated",
                country="United States",
                is_supported_v1=1,
            ),
        ],
    )
    seed_positions(
        portfolio_repository,
        [
            PortfolioPosition(ticker="AAPL", shares=10, cost_basis_per_share=180.0),
            PortfolioPosition(ticker="MSFT", shares=5, cost_basis_per_share=400.0),
            PortfolioPosition(ticker="XOM", shares=8, cost_basis_per_share=100.0),
        ],
    )

    start = date(2026, 1, 1)
    seed_prices(
        prices_repository,
        build_price_rows(
            ticker="AAPL",
            start_price=100.0,
            daily_returns=build_return_pattern(90, 0.0008, 0.00014),
            start_date=start,
        )
        + build_price_rows(
            ticker="MSFT",
            start_price=150.0,
            daily_returns=build_return_pattern(90, 0.0007, 0.00012),
            start_date=start,
        )
        + build_price_rows(
            ticker="XOM",
            start_price=90.0,
            daily_returns=build_return_pattern(90, 0.0006, 0.00010),
            start_date=start,
        ),
    )

    service = OptimizationService()
    service.portfolio_repository = PortfolioRepository(db_path=initialized_db_path)
    service.prices_repository = PricesRepository(db_path=initialized_db_path)
    service.metadata_repository = MetadataRepository(db_path=initialized_db_path)

    result = service.optimize_portfolio(
        model_name="min_variance",
        lookback_days=80,
        max_weight_per_asset=0.50,
        max_weight_per_sector=0.70,
        min_cash_weight=0.10,
    )

    assert result["model_name"] == "min_variance"
    assert result["included_tickers"] == ["AAPL", "MSFT", "XOM"]
    assert result["excluded_tickers_by_reason"] == {}
    assert result["warning_flag"] is True
    assert result["lookback_days_used"] == 80
    assert result["interpretation_message"].startswith("Minimum variance")
    assert isinstance(result["binding_asset_caps"], list)
    assert isinstance(result["binding_sector_caps"], list)
    assert isinstance(result["zero_weight_assets"], list)
    assert isinstance(result["largest_increases"], list)
    assert isinstance(result["largest_decreases"], list)
    assert result["cash_above_minimum_flag"] is False
    assert result["cash_above_minimum_message"] is None
    assert result["cash_weight"] >= 0.10 - 1e-6
    assert round(sum(result["current_weights_by_ticker"].values()), 6) == 1.0
    assert round(sum(result["optimal_weights_by_ticker"].values()) + result["cash_weight"], 6) == 1.0


def test_optimization_service_excludes_unsupported_and_insufficient_history_holdings(
    initialized_db_path: Path,
) -> None:
    metadata_repository = MetadataRepository(db_path=initialized_db_path)
    portfolio_repository = PortfolioRepository(db_path=initialized_db_path)
    prices_repository = PricesRepository(db_path=initialized_db_path)

    seed_metadata(
        metadata_repository,
        [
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
            ),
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
            ),
            AssetMetadataRecord(
                ticker="META",
                company_name="Meta Platforms, Inc.",
                asset_type="stock",
                exchange="NASDAQ",
                currency="USD",
                sector="Technology",
                industry="Internet Content & Information",
                country="United States",
                is_supported_v1=1,
            ),
        ],
    )
    seed_positions(
        portfolio_repository,
        [
            PortfolioPosition(ticker="AAPL", shares=10, cost_basis_per_share=180.0),
            PortfolioPosition(ticker="SPY", shares=2, cost_basis_per_share=500.0),
            PortfolioPosition(ticker="META", shares=4, cost_basis_per_share=450.0),
        ],
    )

    start = date(2026, 1, 1)
    seed_prices(
        prices_repository,
        build_price_rows(
            ticker="AAPL",
            start_price=100.0,
            daily_returns=build_return_pattern(90, 0.0009, 0.00012),
            start_date=start,
        )
        + build_price_rows(
            ticker="SPY",
            start_price=400.0,
            daily_returns=build_return_pattern(90, 0.0005, 0.00008),
            start_date=start,
        )
        + build_price_rows(
            ticker="META",
            start_price=200.0,
            daily_returns=build_return_pattern(40, 0.0007, 0.00010),
            start_date=start,
        ),
    )

    service = OptimizationService()
    service.portfolio_repository = PortfolioRepository(db_path=initialized_db_path)
    service.prices_repository = PricesRepository(db_path=initialized_db_path)
    service.metadata_repository = MetadataRepository(db_path=initialized_db_path)

    result = service.optimize_portfolio(model_name="max_sharpe", lookback_days=90)

    assert result["included_tickers"] == ["AAPL"]
    assert set(result["excluded_tickers_by_reason"]) == {"SPY", "META"}
    assert "Unsupported asset type" in result["excluded_tickers_by_reason"]["SPY"]
    assert "Insufficient return history" in result["excluded_tickers_by_reason"]["META"]
    assert result["interpretation_message"].startswith("Maximum Sharpe")
    assert result["cash_above_minimum_flag"] is True
    assert "active allocation constraints" in str(result["cash_above_minimum_message"])
    assert result["binding_asset_caps"] == ["AAPL"]
    assert result["largest_increases"] == []
    assert len(result["largest_decreases"]) == 1
    assert set(result["optimal_weights_by_ticker"]) == {"AAPL"}
