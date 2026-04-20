from __future__ import annotations

import pytest

from app.providers.alpha_vantage_fundamentals_provider import AlphaVantageFundamentalsSnapshot
from app.services.dcf_prefill_service import DCFPrefillService


class StubFundamentalsProvider:
    """Simple provider stub for deterministic DCF prefill service tests."""

    def __init__(self, snapshot: AlphaVantageFundamentalsSnapshot) -> None:
        self.snapshot = snapshot

    def fetch_fundamentals_snapshot(self, ticker: str) -> AlphaVantageFundamentalsSnapshot:
        return self.snapshot


def build_snapshot(**overrides: float | str | tuple[str, ...] | None) -> AlphaVantageFundamentalsSnapshot:
    """Build a normalized fundamentals snapshot for service tests."""
    base_snapshot = AlphaVantageFundamentalsSnapshot(
        ticker="MSFT",
        company_name="Microsoft Corporation",
        fiscal_date_ending="2024-12-31",
        revenue=1000.0,
        ebit=250.0,
        operating_income=245.0,
        pretax_income=220.0,
        tax_expense=44.0,
        depreciation_and_amortization=50.0,
        capital_expenditures=-80.0,
        total_current_assets=400.0,
        total_current_liabilities=210.0,
        cash_and_equivalents=120.0,
        current_debt=20.0,
        short_term_debt=30.0,
        long_term_debt=70.0,
        combined_total_debt=None,
        shares_outstanding=7500.0,
        normalization_notes=(),
    )
    return AlphaVantageFundamentalsSnapshot(
        ticker=str(overrides.get("ticker", base_snapshot.ticker)),
        company_name=overrides.get("company_name", base_snapshot.company_name),  # type: ignore[arg-type]
        fiscal_date_ending=str(
            overrides.get("fiscal_date_ending", base_snapshot.fiscal_date_ending)
        ),
        revenue=overrides.get("revenue", base_snapshot.revenue),  # type: ignore[arg-type]
        ebit=overrides.get("ebit", base_snapshot.ebit),  # type: ignore[arg-type]
        operating_income=overrides.get(
            "operating_income",
            base_snapshot.operating_income,
        ),  # type: ignore[arg-type]
        pretax_income=overrides.get("pretax_income", base_snapshot.pretax_income),  # type: ignore[arg-type]
        tax_expense=overrides.get("tax_expense", base_snapshot.tax_expense),  # type: ignore[arg-type]
        depreciation_and_amortization=overrides.get(
            "depreciation_and_amortization",
            base_snapshot.depreciation_and_amortization,
        ),  # type: ignore[arg-type]
        capital_expenditures=overrides.get(
            "capital_expenditures",
            base_snapshot.capital_expenditures,
        ),  # type: ignore[arg-type]
        total_current_assets=overrides.get(
            "total_current_assets",
            base_snapshot.total_current_assets,
        ),  # type: ignore[arg-type]
        total_current_liabilities=overrides.get(
            "total_current_liabilities",
            base_snapshot.total_current_liabilities,
        ),  # type: ignore[arg-type]
        cash_and_equivalents=overrides.get(
            "cash_and_equivalents",
            base_snapshot.cash_and_equivalents,
        ),  # type: ignore[arg-type]
        current_debt=overrides.get("current_debt", base_snapshot.current_debt),  # type: ignore[arg-type]
        short_term_debt=overrides.get(
            "short_term_debt",
            base_snapshot.short_term_debt,
        ),  # type: ignore[arg-type]
        long_term_debt=overrides.get("long_term_debt", base_snapshot.long_term_debt),  # type: ignore[arg-type]
        combined_total_debt=overrides.get(
            "combined_total_debt",
            base_snapshot.combined_total_debt,
        ),  # type: ignore[arg-type]
        shares_outstanding=overrides.get(
            "shares_outstanding",
            base_snapshot.shares_outstanding,
        ),  # type: ignore[arg-type]
        normalization_notes=overrides.get(
            "normalization_notes",
            base_snapshot.normalization_notes,
        ),  # type: ignore[arg-type]
    )


def test_dcf_prefill_service_returns_valid_payload() -> None:
    service = DCFPrefillService(provider=StubFundamentalsProvider(build_snapshot()))

    result = service.build_prefill("MSFT")
    payload = result["payload"]

    assert payload["ticker"] == "MSFT"
    assert payload["company_name"] == "Microsoft Corporation"
    assert payload["revenue_0"] == 1000.0
    assert payload["ebit_margin"] == pytest.approx(0.25)
    assert payload["tax_rate"] == pytest.approx(0.20)
    assert payload["da_percent_revenue"] == pytest.approx(0.05)
    assert payload["capex_percent_revenue"] == pytest.approx(0.08)
    assert payload["nwc_percent_revenue"] == pytest.approx(0.09)
    assert payload["cash_and_equivalents"] == 120.0
    assert payload["total_debt"] == 100.0
    assert payload["shares_outstanding"] == 7500.0
    assert result["source"] == "alpha_vantage"
    assert result["fiscal_year"] == 2024
    assert result["missing_fields"] == []


def test_dcf_prefill_service_converts_negative_capex_to_positive_magnitude() -> None:
    service = DCFPrefillService(provider=StubFundamentalsProvider(build_snapshot()))

    result = service.build_prefill("MSFT")

    assert result["payload"]["capex_percent_revenue"] == pytest.approx(0.08)
    assert any(
        "capex_percent_revenue converted a negative cash-flow capex value"
        in note
        for note in result["fallbacks_used"]
    )


def test_dcf_prefill_service_derives_total_debt_from_components() -> None:
    service = DCFPrefillService(
        provider=StubFundamentalsProvider(
            build_snapshot(short_term_debt=25.0, long_term_debt=60.0)
        )
    )

    result = service.build_prefill("MSFT")

    assert result["payload"]["total_debt"] == 85.0


def test_dcf_prefill_service_surfaces_missing_fields_cleanly() -> None:
    service = DCFPrefillService(
        provider=StubFundamentalsProvider(
            build_snapshot(
                pretax_income=None,
                tax_expense=None,
                depreciation_and_amortization=None,
            )
        )
    )

    result = service.build_prefill("MSFT")

    assert result["payload"]["tax_rate"] is None
    assert result["payload"]["da_percent_revenue"] is None
    assert "tax_rate" in result["missing_fields"]
    assert "da_percent_revenue" in result["missing_fields"]
    assert any("tax_rate requires manual review" in flag for flag in result["review_flags"])


def test_dcf_prefill_service_fails_when_snapshot_is_unusable() -> None:
    service = DCFPrefillService(
        provider=StubFundamentalsProvider(build_snapshot(revenue=None))
    )

    with pytest.raises(
        ValueError,
        match="latest annual revenue is missing or invalid",
    ):
        service.build_prefill("MSFT")
