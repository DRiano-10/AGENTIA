from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.dcf_service import DCFService


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for the V1 DCF runner."""
    parser = argparse.ArgumentParser(
        description="Run the deterministic V1 single-company FCFF DCF from a JSON file."
    )
    parser.add_argument(
        "json_path",
        type=Path,
        help="Path to a local JSON assumptions file.",
    )
    return parser


def load_assumptions(json_path: Path) -> dict[str, object]:
    """Load DCF assumptions from a local JSON file."""
    if not json_path.exists():
        raise FileNotFoundError(f"DCF assumptions file not found: {json_path}")

    with json_path.open("r", encoding="utf-8-sig") as file:
        payload = json.load(file)

    if not isinstance(payload, dict):
        raise ValueError("DCF assumptions JSON must contain a single object payload.")

    return payload


def _format_currency(value: float) -> str:
    """Format a float as a readable dollar amount."""
    return f"${value:,.2f}"


def print_forecast_table(forecast_rows: list[dict[str, object]]) -> None:
    """Print the explicit forecast rows in a fixed-width table."""
    print("")
    print(
        "Year  Revenue        EBIT           NOPAT          D&A            Capex          "
        "NWC            Delta NWC      FCFF           PV FCFF"
    )
    print(
        "----  -------------  -------------  -------------  -------------  -------------  "
        "-------------  -------------  -------------  -------------"
    )
    for row in forecast_rows:
        print(
            f"{int(row['year']):>4}  "
            f"{_format_currency(float(row['revenue'])):>13}  "
            f"{_format_currency(float(row['ebit'])):>13}  "
            f"{_format_currency(float(row['nopat'])):>13}  "
            f"{_format_currency(float(row['da'])):>13}  "
            f"{_format_currency(float(row['capex'])):>13}  "
            f"{_format_currency(float(row['nwc'])):>13}  "
            f"{_format_currency(float(row['delta_nwc'])):>13}  "
            f"{_format_currency(float(row['fcff'])):>13}  "
            f"{_format_currency(float(row['present_value_fcff'])):>13}"
        )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        assumptions = load_assumptions(args.json_path)
        result = DCFService().run_dcf(assumptions)
    except Exception as error:
        raise SystemExit(f"Unable to run DCF: {error}") from error

    print(f"Company: {result['company_name']}")
    print(f"Ticker: {result['ticker']}")
    print(f"Enterprise Value: {_format_currency(float(result['enterprise_value']))}")
    print(f"Equity Value: {_format_currency(float(result['equity_value']))}")
    print(f"Implied Value Per Share: {_format_currency(float(result['implied_value_per_share']))}")
    print(f"Terminal Value: {_format_currency(float(result['terminal_value']))}")

    print_forecast_table(result["forecast_rows"])


if __name__ == "__main__":
    main()
