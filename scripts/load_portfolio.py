from __future__ import annotations

import argparse
import csv
from pathlib import Path

from app.repositories.portfolio_repository import PortfolioPosition, PortfolioRepository


REQUIRED_COLUMNS = {"ticker", "shares"}
OPTIONAL_COLUMNS = {"cost_basis_per_share", "target_weight", "notes"}


def _parse_float(value: str, field_name: str, row_number: int) -> float:
    """Parse a numeric field and raise a clear error on failure."""
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(
            f"Invalid numeric value for '{field_name}' on row {row_number}: {value!r}"
        ) from exc


def _normalize_ticker(ticker: str, row_number: int) -> str:
    """Normalize and validate ticker."""
    normalized = ticker.strip().upper()
    if not normalized:
        raise ValueError(f"Ticker is required on row {row_number}.")
    return normalized


def load_portfolio_csv(csv_path: Path) -> list[PortfolioPosition]:
    """Load, validate, and normalize portfolio positions from a CSV file."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Portfolio file not found: {csv_path}")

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

        positions: list[PortfolioPosition] = []
        seen_tickers: set[str] = set()

        for row_number, row in enumerate(reader, start=2):
            ticker = _normalize_ticker(row.get("ticker", ""), row_number)

            if ticker in seen_tickers:
                raise ValueError(
                    f"Duplicate ticker in upload on row {row_number}: {ticker}"
                )
            seen_tickers.add(ticker)

            shares_raw = (row.get("shares") or "").strip()
            if not shares_raw:
                raise ValueError(f"'shares' is required on row {row_number}.")
            shares = _parse_float(shares_raw, "shares", row_number)
            if shares < 0:
                raise ValueError(f"'shares' must be >= 0 on row {row_number}.")

            cost_basis_raw = (row.get("cost_basis_per_share") or "").strip()
            cost_basis = None
            if cost_basis_raw:
                cost_basis = _parse_float(cost_basis_raw, "cost_basis_per_share", row_number)
                if cost_basis < 0:
                    raise ValueError(
                        f"'cost_basis_per_share' must be >= 0 on row {row_number}."
                    )

            target_weight_raw = (row.get("target_weight") or "").strip()
            target_weight = None
            if target_weight_raw:
                target_weight = _parse_float(target_weight_raw, "target_weight", row_number)
                if not 0 <= target_weight <= 1:
                    raise ValueError(
                        f"'target_weight' must be between 0 and 1 on row {row_number}."
                    )

            notes = (row.get("notes") or "").strip() or None

            positions.append(
                PortfolioPosition(
                    ticker=ticker,
                    shares=shares,
                    cost_basis_per_share=cost_basis,
                    target_weight=target_weight,
                    notes=notes,
                )
            )

    return positions


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load portfolio positions from a CSV file into SQLite."
    )
    parser.add_argument("csv_path", type=Path, help="Path to the portfolio CSV file.")
    args = parser.parse_args()

    positions = load_portfolio_csv(args.csv_path)

    repository = PortfolioRepository()
    for position in positions:
        repository.upsert_position(position)

    print(f"Loaded {len(positions)} portfolio position(s) successfully.")


if __name__ == "__main__":
    main()