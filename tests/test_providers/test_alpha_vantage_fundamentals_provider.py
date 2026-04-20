from __future__ import annotations

import httpx
import pytest

from app.providers.alpha_vantage_fundamentals_provider import (
    AlphaVantageConfigurationError,
    AlphaVantageFundamentalsProvider,
    AlphaVantageProviderError,
)


def build_provider_payloads() -> dict[str, dict[str, object]]:
    """Return deterministic Alpha Vantage fundamentals payloads for tests."""
    return {
        "OVERVIEW": {
            "Symbol": "MSFT",
            "Name": "Microsoft Corporation",
            "SharesOutstanding": "7500",
        },
        "INCOME_STATEMENT": {
            "annualReports": [
                {
                    "fiscalDateEnding": "2024-12-31",
                    "totalRevenue": "1000",
                    "ebit": "250",
                    "operatingIncome": "240",
                    "incomeBeforeTax": "220",
                    "incomeTaxExpense": "44",
                },
                {
                    "fiscalDateEnding": "2023-12-31",
                    "totalRevenue": "900",
                    "ebit": "200",
                    "operatingIncome": "195",
                    "incomeBeforeTax": "180",
                    "incomeTaxExpense": "36",
                },
            ]
        },
        "BALANCE_SHEET": {
            "annualReports": [
                {
                    "fiscalDateEnding": "2024-12-31",
                    "cashAndCashEquivalentsAtCarryingValue": "120",
                    "shortTermDebt": "30",
                    "longTermDebt": "70",
                    "totalCurrentAssets": "400",
                    "totalCurrentLiabilities": "210",
                },
                {
                    "fiscalDateEnding": "2023-12-31",
                    "cashAndCashEquivalentsAtCarryingValue": "90",
                    "shortTermDebt": "25",
                    "longTermDebt": "65",
                    "totalCurrentAssets": "360",
                    "totalCurrentLiabilities": "205",
                },
            ]
        },
        "CASH_FLOW": {
            "annualReports": [
                {
                    "fiscalDateEnding": "2024-12-31",
                    "depreciationDepletionAndAmortization": "50",
                    "capitalExpenditures": "-80",
                },
                {
                    "fiscalDateEnding": "2023-12-31",
                    "depreciationDepletionAndAmortization": "45",
                    "capitalExpenditures": "-70",
                },
            ]
        },
    }


def build_mock_client(payloads: dict[str, dict[str, object]]) -> httpx.Client:
    """Build an httpx client that returns payloads keyed by Alpha Vantage function."""

    def handler(request: httpx.Request) -> httpx.Response:
        function_name = request.url.params["function"]
        return httpx.Response(200, json=payloads[function_name])

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_provider_requires_api_key_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALPHA_VANTAGE_API_KEY", raising=False)

    with pytest.raises(
        AlphaVantageConfigurationError,
        match="ALPHA_VANTAGE_API_KEY is required",
    ):
        AlphaVantageFundamentalsProvider()


def test_provider_fetches_latest_common_annual_snapshot() -> None:
    provider = AlphaVantageFundamentalsProvider(
        api_key="test-key",
        client=build_mock_client(build_provider_payloads()),
    )

    snapshot = provider.fetch_fundamentals_snapshot("msft")

    assert snapshot.ticker == "MSFT"
    assert snapshot.company_name == "Microsoft Corporation"
    assert snapshot.fiscal_date_ending == "2024-12-31"
    assert snapshot.fiscal_year == 2024
    assert snapshot.revenue == 1000.0
    assert snapshot.ebit == 250.0
    assert snapshot.cash_and_equivalents == 120.0
    assert snapshot.short_term_debt == 30.0
    assert snapshot.long_term_debt == 70.0
    assert snapshot.shares_outstanding == 7500.0


def test_provider_selects_latest_common_annual_period() -> None:
    payloads = build_provider_payloads()
    payloads["INCOME_STATEMENT"] = {
        "annualReports": [
            {
                "fiscalDateEnding": "2025-12-31",
                "totalRevenue": "1100",
                "ebit": "280",
                "operatingIncome": "275",
                "incomeBeforeTax": "250",
                "incomeTaxExpense": "50",
            },
            {
                "fiscalDateEnding": "2024-12-31",
                "totalRevenue": "1000",
                "ebit": "250",
                "operatingIncome": "240",
                "incomeBeforeTax": "220",
                "incomeTaxExpense": "44",
            },
        ]
    }

    provider = AlphaVantageFundamentalsProvider(
        api_key="test-key",
        client=build_mock_client(payloads),
    )

    snapshot = provider.fetch_fundamentals_snapshot("MSFT")

    assert snapshot.fiscal_date_ending == "2024-12-31"
    assert snapshot.revenue == 1000.0


def test_provider_raises_for_unusable_statement_payload() -> None:
    payloads = build_provider_payloads()
    payloads["CASH_FLOW"] = {"annualReports": []}

    provider = AlphaVantageFundamentalsProvider(
        api_key="test-key",
        client=build_mock_client(payloads),
    )

    with pytest.raises(
        AlphaVantageProviderError,
        match="did not include annual reports",
    ):
        provider.fetch_fundamentals_snapshot("MSFT")
