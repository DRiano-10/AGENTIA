from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv(ROOT_DIR / ".env")

from app.services.dcf_prefill_service import DCFPrefillService


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Alpha Vantage DCF prefill."""
    parser = argparse.ArgumentParser(
        description=(
            "Prefill DCF V1-compatible historical assumptions for one ticker using "
            "Alpha Vantage annual fundamentals."
        )
    )
    parser.add_argument("ticker", help="Ticker symbol to prefill, for example MSFT.")
    return parser


def _format_value(value: object) -> str:
    """Format CLI output values while keeping missing fields explicit."""
    if value is None:
        return "MISSING"
    if isinstance(value, float):
        return f"{value:,.6f}"
    return str(value)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        result = DCFPrefillService().build_prefill(args.ticker)
    except Exception as error:
        raise SystemExit(f"Unable to prefill DCF assumptions: {error}") from error

    payload = result["payload"]

    print("DCF Prefill Payload")
    print("-------------------")
    print(f"Ticker: {_format_value(payload['ticker'])}")
    print(f"Company Name: {_format_value(payload['company_name'])}")
    print(f"Revenue 0: {_format_value(payload['revenue_0'])}")
    print(f"EBIT Margin: {_format_value(payload['ebit_margin'])}")
    print(f"Tax Rate: {_format_value(payload['tax_rate'])}")
    print(f"D&A % Revenue: {_format_value(payload['da_percent_revenue'])}")
    print(f"Capex % Revenue: {_format_value(payload['capex_percent_revenue'])}")
    print(f"NWC % Revenue: {_format_value(payload['nwc_percent_revenue'])}")
    print(f"Cash and Equivalents: {_format_value(payload['cash_and_equivalents'])}")
    print(f"Total Debt: {_format_value(payload['total_debt'])}")
    print(f"Shares Outstanding: {_format_value(payload['shares_outstanding'])}")

    print("")
    print("Metadata")
    print("--------")
    print(f"Source: {_format_value(result['source'])}")
    print(f"Fiscal Year: {_format_value(result['fiscal_year'])}")
    print(f"Missing Fields: {', '.join(result['missing_fields']) or 'None'}")
    print(f"Fallbacks Used: {', '.join(result['fallbacks_used']) or 'None'}")
    print(f"Review Flags: {', '.join(result['review_flags']) or 'None'}")


if __name__ == "__main__":
    main()
