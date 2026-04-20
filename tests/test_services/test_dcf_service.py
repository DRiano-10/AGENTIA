from __future__ import annotations

import pytest

from app.services.dcf_service import DCFService


def build_service_payload() -> dict[str, float | str]:
    """Return a deterministic DCF payload for service tests."""
    return {
        "ticker": "MSFT",
        "company_name": "Microsoft Corp.",
        "revenue_0": 100.0,
        "ebit_margin": 0.20,
        "tax_rate": 0.25,
        "da_percent_revenue": 0.03,
        "capex_percent_revenue": 0.04,
        "nwc_percent_revenue": 0.10,
        "revenue_growth_year_1": 0.08,
        "revenue_growth_year_2": 0.07,
        "revenue_growth_year_3": 0.06,
        "revenue_growth_year_4": 0.05,
        "revenue_growth_year_5": 0.04,
        "wacc": 0.10,
        "terminal_growth_rate": 0.03,
        "cash_and_equivalents": 30.0,
        "total_debt": 10.0,
        "shares_outstanding": 20.0,
    }


def test_dcf_service_returns_valid_result() -> None:
    service = DCFService()

    result = service.run_dcf(build_service_payload())

    assert result["ticker"] == "MSFT"
    assert result["company_name"] == "Microsoft Corp."
    assert len(result["forecast_rows"]) == 5
    assert result["enterprise_value"] > 0
    assert result["equity_value"] > 0
    assert result["implied_value_per_share"] > 0


def test_dcf_service_surfaces_validation_failures() -> None:
    service = DCFService()
    payload = build_service_payload()
    payload["wacc"] = 0.02
    payload["terminal_growth_rate"] = 0.03

    with pytest.raises(ValueError, match="wacc must be greater than terminal_growth_rate"):
        service.run_dcf(payload)
