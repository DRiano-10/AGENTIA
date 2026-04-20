from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.repositories.watchlist_repository import WatchlistItem, WatchlistRepository


REQUIRED_COLUMNS = {"ticker"}
OPTIONAL_COLUMNS = {"priority", "thesis_note"}


def _normalize_ticker(ticker: str, row_number: int) -> str:
    """Normalize and validate ticker input from a watchlist CSV row."""
    normalized = ticker.strip().upper()
    if not normalized:
        raise ValueError(f"Ticker is required on row {row_number}.")
    return normalized


def _parse_priority(value: str, row_number: int) -> int:
    """Parse and validate an optional positive integer priority."""
    try:
        priority = int(value)
    except ValueError as exc:
        raise ValueError(
            f"Invalid integer value for 'priority' on row {row_number}: {value!r}"
        ) from exc

    if priority <= 0:
        raise ValueError(f"'priority' must be > 0 on row {row_number}.")

    return priority


def load_watchlist_csv(csv_path: Path) -> list[WatchlistItem]:
    """Load, validate, and normalize watchlist items from a CSV file."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Watchlist file not found: {csv_path}")

    with csv_path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("The CSV file is empty or missing headers.")

        headers = {header.strip() for header in reader.fieldnames}
        missing = REQUIRED_COLUMNS - headers
        if missing:
            raise ValueError(
                f"Missing required columns: {', '.join(sorted(missing))}"
            )

        items: list[WatchlistItem] = []
        seen_tickers: set[str] = set()

        for row_number, row in enumerate(reader, start=2):
            ticker = _normalize_ticker(row.get("ticker", ""), row_number)

            if ticker in seen_tickers:
                raise ValueError(
                    f"Duplicate ticker in upload on row {row_number}: {ticker}"
                )
            seen_tickers.add(ticker)

            priority_raw = (row.get("priority") or "").strip()
            priority = None
            if priority_raw:
                priority = _parse_priority(priority_raw, row_number)

            thesis_note = (row.get("thesis_note") or "").strip() or None

            items.append(
                WatchlistItem(
                    ticker=ticker,
                    priority=priority,
                    thesis_note=thesis_note,
                )
            )

    return items


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load watchlist items from a CSV file into SQLite."
    )
    parser.add_argument("csv_path", type=Path, help="Path to the watchlist CSV file.")
    args = parser.parse_args()

    items = load_watchlist_csv(args.csv_path)

    repository = WatchlistRepository()
    for item in items:
        repository.upsert_item(item)

    print(f"Loaded {len(items)} watchlist item(s) successfully.")


if __name__ == "__main__":
    main()
