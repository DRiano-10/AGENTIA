from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from typing import Any, Mapping

import httpx


DEFAULT_ALPHA_VANTAGE_BASE_URL = "https://www.alphavantage.co/query"


class AlphaVantageConfigurationError(ValueError):
    """Raised when Alpha Vantage provider configuration is incomplete."""


class AlphaVantageProviderError(RuntimeError):
    """Raised when Alpha Vantage returns unusable fundamentals data."""


@dataclass(frozen=True)
class AlphaVantageFundamentalsSnapshot:
    """Normalized latest common annual fundamentals snapshot for one ticker."""

    ticker: str
    company_name: str | None
    fiscal_date_ending: str
    revenue: float | None
    ebit: float | None
    operating_income: float | None
    pretax_income: float | None
    tax_expense: float | None
    depreciation_and_amortization: float | None
    capital_expenditures: float | None
    total_current_assets: float | None
    total_current_liabilities: float | None
    cash_and_equivalents: float | None
    current_debt: float | None
    short_term_debt: float | None
    long_term_debt: float | None
    combined_total_debt: float | None
    shares_outstanding: float | None
    source: str = "alpha_vantage"
    normalization_notes: tuple[str, ...] = ()

    @property
    def fiscal_year(self) -> int:
        """Return the fiscal year component of the selected annual snapshot."""
        return int(self.fiscal_date_ending[:4])


class AlphaVantageFundamentalsProvider:
    """Fetch and normalize Alpha Vantage annual fundamentals for DCF prefill."""

    source_name = "alpha_vantage"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        resolved_api_key = (api_key or os.getenv("ALPHA_VANTAGE_API_KEY", "")).strip()
        if not resolved_api_key:
            raise AlphaVantageConfigurationError(
                "ALPHA_VANTAGE_API_KEY is required for Alpha Vantage DCF prefill."
            )

        resolved_base_url = (
            base_url
            or os.getenv("ALPHA_VANTAGE_BASE_URL", "")
            or DEFAULT_ALPHA_VANTAGE_BASE_URL
        ).strip()

        self.api_key = resolved_api_key
        self.base_url = resolved_base_url or DEFAULT_ALPHA_VANTAGE_BASE_URL
        self.client = client or httpx.Client(timeout=30.0)

    def fetch_fundamentals_snapshot(self, ticker: str) -> AlphaVantageFundamentalsSnapshot:
        """Fetch the latest common annual fundamentals snapshot for one ticker."""
        normalized_ticker = ticker.strip().upper()
        if not normalized_ticker:
            raise ValueError("ticker is required.")

        overview_payload = self._fetch_json("OVERVIEW", normalized_ticker)
        income_payload = self._fetch_json("INCOME_STATEMENT", normalized_ticker)
        balance_payload = self._fetch_json("BALANCE_SHEET", normalized_ticker)
        cash_flow_payload = self._fetch_json("CASH_FLOW", normalized_ticker)

        income_reports = _map_annual_reports(income_payload, "INCOME_STATEMENT")
        balance_reports = _map_annual_reports(balance_payload, "BALANCE_SHEET")
        cash_flow_reports = _map_annual_reports(cash_flow_payload, "CASH_FLOW")

        common_periods = set(income_reports) & set(balance_reports) & set(cash_flow_reports)
        if not common_periods:
            raise AlphaVantageProviderError(
                f"No common annual fiscal period was available across Alpha Vantage statements "
                f"for ticker {normalized_ticker}."
            )

        selected_period = max(common_periods, key=_parse_date)
        income_report = income_reports[selected_period]
        balance_report = balance_reports[selected_period]
        cash_flow_report = cash_flow_reports[selected_period]

        normalization_notes: list[str] = []
        company_name = _clean_optional_string(overview_payload.get("Name"))
        if company_name is None:
            company_name = normalized_ticker
            normalization_notes.append(
                "company_name defaulted to the ticker because Alpha Vantage did not return "
                "a usable company name."
            )

        cash_and_equivalents = _first_numeric(
            balance_report,
            "cashAndCashEquivalentsAtCarryingValue",
        )
        if cash_and_equivalents is None:
            cash_and_equivalents = _first_numeric(balance_report, "cashAndShortTermInvestments")
            if cash_and_equivalents is not None:
                normalization_notes.append(
                    "cash_and_equivalents used a broader cash-plus-short-term-investments balance "
                    "because a pure cash-and-equivalents field was unavailable."
                )

        shares_outstanding = _first_numeric(overview_payload, "SharesOutstanding")
        if shares_outstanding is None:
            shares_outstanding = _first_numeric(balance_report, "commonStockSharesOutstanding")
            if shares_outstanding is not None:
                normalization_notes.append(
                    "shares_outstanding used a balance-sheet share count fallback because the "
                    "overview share count field was unavailable."
                )

        return AlphaVantageFundamentalsSnapshot(
            ticker=normalized_ticker,
            company_name=company_name,
            fiscal_date_ending=selected_period,
            revenue=_first_numeric(income_report, "totalRevenue"),
            ebit=_first_numeric(income_report, "ebit"),
            operating_income=_first_numeric(income_report, "operatingIncome"),
            pretax_income=_first_numeric(income_report, "incomeBeforeTax"),
            tax_expense=_first_numeric(income_report, "incomeTaxExpense"),
            depreciation_and_amortization=_first_numeric(
                cash_flow_report,
                "depreciationDepletionAndAmortization",
                "depreciationAndAmortization",
                "depreciation",
            ),
            capital_expenditures=_first_numeric(cash_flow_report, "capitalExpenditures"),
            total_current_assets=_first_numeric(balance_report, "totalCurrentAssets"),
            total_current_liabilities=_first_numeric(balance_report, "totalCurrentLiabilities"),
            cash_and_equivalents=cash_and_equivalents,
            current_debt=_first_numeric(
                balance_report,
                "currentDebt",
                "currentLongTermDebt",
            ),
            short_term_debt=_first_numeric(
                balance_report,
                "shortTermDebt",
                "currentDebt",
                "currentLongTermDebt",
            ),
            long_term_debt=_first_numeric(
                balance_report,
                "longTermDebt",
                "longTermDebtNoncurrent",
            ),
            combined_total_debt=_first_numeric(balance_report, "shortLongTermDebtTotal"),
            shares_outstanding=shares_outstanding,
            normalization_notes=tuple(normalization_notes),
        )

    def _fetch_json(self, function_name: str, ticker: str) -> dict[str, Any]:
        """Execute one Alpha Vantage REST fundamentals request and return JSON."""
        try:
            response = self.client.get(
                self.base_url,
                params={
                    "function": function_name,
                    "symbol": ticker,
                    "apikey": self.api_key,
                },
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise AlphaVantageProviderError(
                f"Alpha Vantage request for {function_name} failed for ticker {ticker}: {exc}"
            ) from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise AlphaVantageProviderError(
                f"Alpha Vantage request for {function_name} returned invalid JSON for "
                f"ticker {ticker}."
            ) from exc

        if not isinstance(payload, dict):
            raise AlphaVantageProviderError(
                f"Alpha Vantage request for {function_name} returned an invalid payload for "
                f"ticker {ticker}."
            )

        for error_key in ("Error Message", "Note", "Information"):
            message = _clean_optional_string(payload.get(error_key))
            if message:
                raise AlphaVantageProviderError(
                    f"Alpha Vantage request for {function_name} returned unusable data for "
                    f"ticker {ticker}: {message}"
                )

        return payload


def _map_annual_reports(
    payload: Mapping[str, Any],
    function_name: str,
) -> dict[str, Mapping[str, Any]]:
    """Map annual Alpha Vantage statement rows by fiscal date."""
    annual_reports = payload.get("annualReports")
    if not isinstance(annual_reports, list) or not annual_reports:
        raise AlphaVantageProviderError(
            f"Alpha Vantage {function_name} payload did not include annual reports."
        )

    reports_by_period: dict[str, Mapping[str, Any]] = {}
    for report in annual_reports:
        if not isinstance(report, Mapping):
            continue

        fiscal_date_ending = _clean_optional_string(report.get("fiscalDateEnding"))
        if fiscal_date_ending is None:
            continue

        reports_by_period[fiscal_date_ending] = report

    if not reports_by_period:
        raise AlphaVantageProviderError(
            f"Alpha Vantage {function_name} payload did not include usable annual reports."
        )

    return reports_by_period


def _parse_date(value: str) -> date:
    """Parse an ISO date string for annual period selection."""
    return date.fromisoformat(value)


def _first_numeric(payload: Mapping[str, Any], *field_names: str) -> float | None:
    """Return the first parseable numeric value from the given field names."""
    for field_name in field_names:
        if field_name not in payload:
            continue

        parsed = _parse_optional_float(payload.get(field_name))
        if parsed is not None:
            return parsed

    return None


def _parse_optional_float(value: Any) -> float | None:
    """Parse a provider value into a float or return None when unavailable."""
    if value is None:
        return None

    if isinstance(value, str):
        normalized = value.strip()
        if not normalized or normalized.lower() in {"none", "null"}:
            return None
        value = normalized

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _clean_optional_string(value: Any) -> str | None:
    """Return a stripped string or None when the value is blank."""
    if value is None:
        return None

    normalized = str(value).strip()
    return normalized or None
