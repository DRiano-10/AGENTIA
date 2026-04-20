from __future__ import annotations

from pathlib import Path

import pytest

from app.repositories.portfolio_repository import PortfolioPosition, PortfolioRepository
from app.repositories.watchlist_repository import WatchlistItem, WatchlistRepository
from scripts.load_watchlist import load_watchlist_csv
from scripts.refresh_prices import get_default_tracked_tickers


def _write_csv(csv_path: Path, content: str) -> None:
    csv_path.write_text(content, encoding="utf-8")


def test_upsert_and_list_active_items(initialized_db_path: Path) -> None:
    repository = WatchlistRepository(initialized_db_path)

    repository.upsert_item(
        WatchlistItem(
            ticker="amzn",
            priority=1,
            thesis_note="Large cap platform",
        )
    )

    items = repository.list_active_items()

    assert len(items) == 1
    assert items[0].ticker == "AMZN"
    assert items[0].priority == 1
    assert items[0].thesis_note == "Large cap platform"
    assert items[0].is_active == 1


def test_upsert_updates_existing_item(initialized_db_path: Path) -> None:
    repository = WatchlistRepository(initialized_db_path)

    repository.upsert_item(
        WatchlistItem(
            ticker="META",
            priority=2,
            thesis_note="Initial thesis",
        )
    )

    repository.upsert_item(
        WatchlistItem(
            ticker="META",
            priority=1,
            thesis_note="Updated thesis",
        )
    )

    items = repository.list_active_items()

    assert len(items) == 1
    assert items[0].ticker == "META"
    assert items[0].priority == 1
    assert items[0].thesis_note == "Updated thesis"


def test_list_active_items_excludes_inactive_rows(initialized_db_path: Path) -> None:
    repository = WatchlistRepository(initialized_db_path)

    repository.upsert_item(WatchlistItem(ticker="GOOGL", priority=1))
    repository.upsert_item(WatchlistItem(ticker="NFLX", priority=2, is_active=0))

    items = repository.list_active_items()

    assert [item.ticker for item in items] == ["GOOGL"]


def test_list_active_items_orders_by_priority_then_ticker(initialized_db_path: Path) -> None:
    repository = WatchlistRepository(initialized_db_path)

    repository.upsert_item(WatchlistItem(ticker="MSFT", priority=2))
    repository.upsert_item(WatchlistItem(ticker="AMZN", priority=1))
    repository.upsert_item(WatchlistItem(ticker="META", priority=1))
    repository.upsert_item(WatchlistItem(ticker="GOOGL", priority=None))

    items = repository.list_active_items()

    assert [item.ticker for item in items] == ["AMZN", "META", "MSFT", "GOOGL"]


def test_deactivate_item(initialized_db_path: Path) -> None:
    repository = WatchlistRepository(initialized_db_path)

    repository.upsert_item(WatchlistItem(ticker="NVDA", priority=1))
    repository.deactivate_item("nvda")

    items = repository.list_active_items()

    assert items == []


def test_load_watchlist_csv_normalizes_rows(repo_tmp_path: Path) -> None:
    csv_path = repo_tmp_path / "watchlist.csv"
    _write_csv(
        csv_path,
        "ticker,priority,thesis_note\namzn,1,Large cap platform\nmeta,,Margin strength\n",
    )

    items = load_watchlist_csv(csv_path)

    assert items == [
        WatchlistItem(ticker="AMZN", priority=1, thesis_note="Large cap platform"),
        WatchlistItem(ticker="META", priority=None, thesis_note="Margin strength"),
    ]


def test_load_watchlist_csv_trims_ticker_and_blank_note_to_none(repo_tmp_path: Path) -> None:
    csv_path = repo_tmp_path / "watchlist.csv"
    _write_csv(
        csv_path,
        "ticker,priority,thesis_note\n  amzn  ,1,   \n",
    )

    items = load_watchlist_csv(csv_path)

    assert items == [
        WatchlistItem(ticker="AMZN", priority=1, thesis_note=None),
    ]


def test_load_watchlist_csv_rejects_duplicate_tickers(repo_tmp_path: Path) -> None:
    csv_path = repo_tmp_path / "watchlist.csv"
    _write_csv(
        csv_path,
        "ticker,priority,thesis_note\nAMZN,1,First row\namzn,2,Duplicate row\n",
    )

    with pytest.raises(ValueError, match="Duplicate ticker"):
        load_watchlist_csv(csv_path)


@pytest.mark.parametrize("priority", ["abc", "1.5", "0", "-1"])
def test_load_watchlist_csv_rejects_invalid_priority(
    repo_tmp_path: Path,
    priority: str,
) -> None:
    csv_path = repo_tmp_path / "watchlist.csv"
    _write_csv(
        csv_path,
        f"ticker,priority,thesis_note\nAMZN,{priority},Large cap platform\n",
    )

    with pytest.raises(ValueError):
        load_watchlist_csv(csv_path)


def test_load_watchlist_csv_rejects_empty_ticker(repo_tmp_path: Path) -> None:
    csv_path = repo_tmp_path / "watchlist.csv"
    _write_csv(
        csv_path,
        "ticker,priority,thesis_note\n,1,Missing ticker\n",
    )

    with pytest.raises(ValueError, match="Ticker is required"):
        load_watchlist_csv(csv_path)


def test_load_watchlist_csv_rejects_missing_ticker_column(repo_tmp_path: Path) -> None:
    csv_path = repo_tmp_path / "watchlist.csv"
    _write_csv(
        csv_path,
        "priority,thesis_note\n1,Large cap platform\n",
    )

    with pytest.raises(ValueError, match="Missing required columns"):
        load_watchlist_csv(csv_path)


def test_get_default_tracked_tickers_includes_watchlist_and_benchmarks(
    initialized_db_path: Path,
) -> None:
    portfolio_repository = PortfolioRepository(initialized_db_path)
    watchlist_repository = WatchlistRepository(initialized_db_path)

    portfolio_repository.upsert_position(
        PortfolioPosition(
            ticker="AAPL",
            shares=10,
        )
    )
    portfolio_repository.upsert_position(
        PortfolioPosition(
            ticker="SPY",
            shares=1,
        )
    )
    watchlist_repository.upsert_item(WatchlistItem(ticker="MSFT", priority=1))
    watchlist_repository.upsert_item(WatchlistItem(ticker="qqq", priority=2))

    tickers = get_default_tracked_tickers(db_path=initialized_db_path)

    assert tickers == ["AAPL", "SPY", "MSFT", "QQQ"]
