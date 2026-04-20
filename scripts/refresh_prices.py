from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import settings
from app.providers import YahooPriceProvider
from app.repositories.metadata_repository import MetadataRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.prices_repository import PricesRepository
from app.repositories.watchlist_repository import WatchlistRepository


def default_start_date() -> str:
    """Return the default start date for historical price refresh."""
    return (date.today() - timedelta(days=365 * 2)).strftime("%Y-%m-%d")


def normalize_ticker_list(raw_tickers: list[str]) -> list[str]:
    """Normalize, uppercase, and deduplicate ticker inputs preserving order."""
    normalized: list[str] = []
    seen: set[str] = set()

    for raw_ticker in raw_tickers:
        ticker = raw_ticker.strip().upper()
        if not ticker or ticker in seen:
            continue
        seen.add(ticker)
        normalized.append(ticker)

    return normalized


def get_default_tracked_tickers(
    db_path: Path | None = None,
) -> list[str]:
    """Build the default ticker list from portfolio, watchlist, and benchmarks."""
    portfolio_repository = PortfolioRepository(db_path=db_path)
    watchlist_repository = WatchlistRepository(db_path=db_path)

    positions = portfolio_repository.list_active_positions()
    watchlist_items = watchlist_repository.list_active_items()

    tickers = [position.ticker for position in positions]
    tickers.extend(item.ticker for item in watchlist_items)
    tickers.extend([settings.default_benchmark, settings.secondary_benchmark])

    return normalize_ticker_list(tickers)


def refresh_prices(
    tickers: list[str],
    start_date: str,
    end_date: str | None = None,
) -> dict[str, int]:
    """Refresh prices and minimal metadata for a list of tickers."""
    provider = YahooPriceProvider()
    metadata_repository = MetadataRepository()
    prices_repository = PricesRepository()

    total_metadata = 0
    total_prices = 0

    for ticker in tickers:
        metadata_record = provider.fetch_asset_metadata(ticker)
        metadata_repository.upsert_metadata(metadata_record)
        total_metadata += 1

        price_rows = provider.fetch_price_history(
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
        )
        inserted = prices_repository.upsert_prices(price_rows)
        total_prices += inserted

        print(f"{ticker}: upserted {inserted} daily price row(s)")

    return {
        "tickers_processed": len(tickers),
        "metadata_rows": total_metadata,
        "price_rows": total_prices,
    }


def build_parser() -> argparse.ArgumentParser:
    """Create CLI parser for daily price refresh."""
    parser = argparse.ArgumentParser(
        description="Refresh Yahoo daily prices for tracked tickers."
    )
    parser.add_argument(
        "--tickers",
        nargs="*",
        default=None,
        help=(
            "Optional list of tickers. If omitted, uses active portfolio tickers, "
            "active watchlist tickers, and benchmarks."
        ),
    )
    parser.add_argument(
        "--start-date",
        default=default_start_date(),
        help="Historical start date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--end-date",
        default=None,
        help="Optional historical end date in YYYY-MM-DD format.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    tickers = (
        normalize_ticker_list(args.tickers)
        if args.tickers
        else get_default_tracked_tickers()
    )

    if not tickers:
        raise ValueError(
            "No tickers available to refresh. Load a portfolio or watchlist first, "
            "or pass --tickers explicitly."
        )

    summary = refresh_prices(
        tickers=tickers,
        start_date=args.start_date,
        end_date=args.end_date,
    )

    print(
        "Refresh complete. "
        f"Tickers processed: {summary['tickers_processed']}, "
        f"metadata rows upserted: {summary['metadata_rows']}, "
        f"price rows upserted: {summary['price_rows']}"
    )


if __name__ == "__main__":
    main()
