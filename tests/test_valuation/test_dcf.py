from __future__ import annotations

import math

import pytest

from app.valuation.dcf import DCFInputs, run_fcff_dcf


def build_growth_assumptions() -> dict[str, float | str]:
    """Return a deterministic DCF payload with non-zero revenue growth."""
    return {
        "ticker": "ACME",
        "company_name": "Acme Corp.",
        "revenue_0": 100.0,
        "ebit_margin": 0.20,
        "tax_rate": 0.25,
        "da_percent_revenue": 0.03,
        "capex_percent_revenue": 0.04,
        "nwc_percent_revenue": 0.10,
        "revenue_growth_year_1": 0.10,
        "revenue_growth_year_2": 0.05,
        "revenue_growth_year_3": 0.00,
        "revenue_growth_year_4": -0.05,
        "revenue_growth_year_5": 0.02,
        "wacc": 0.10,
        "terminal_growth_rate": 0.03,
        "cash_and_equivalents": 20.0,
        "total_debt": 5.0,
        "shares_outstanding": 10.0,
    }


def build_constant_assumptions() -> dict[str, float | str]:
    """Return a deterministic DCF payload with flat revenue for exact valuation checks."""
    assumptions = build_growth_assumptions()
    assumptions.update(
        {
            "revenue_growth_year_1": 0.0,
            "revenue_growth_year_2": 0.0,
            "revenue_growth_year_3": 0.0,
            "revenue_growth_year_4": 0.0,
            "revenue_growth_year_5": 0.0,
        }
    )
    return assumptions


def test_dcf_generates_five_forecast_rows() -> None:
    result = run_fcff_dcf(build_growth_assumptions())

    forecast_rows = result["forecast_rows"]
    assert len(forecast_rows) == 5
    assert [row["year"] for row in forecast_rows] == [1, 2, 3, 4, 5]


def test_dcf_fcff_calculation_matches_documented_formula() -> None:
    result = run_fcff_dcf(build_growth_assumptions())
    year_1 = result["forecast_rows"][0]

    assert math.isclose(year_1["revenue"], 110.0, rel_tol=1e-9)
    assert math.isclose(year_1["ebit"], 22.0, rel_tol=1e-9)
    assert math.isclose(year_1["nopat"], 16.5, rel_tol=1e-9)
    assert math.isclose(year_1["da"], 3.3, rel_tol=1e-9)
    assert math.isclose(year_1["capex"], 4.4, rel_tol=1e-9)
    assert math.isclose(year_1["nwc"], 11.0, rel_tol=1e-9)
    assert math.isclose(year_1["delta_nwc"], 1.0, rel_tol=1e-9)
    assert math.isclose(year_1["fcff"], 14.4, rel_tol=1e-9)


def test_dcf_terminal_value_calculation_is_correct() -> None:
    result = run_fcff_dcf(build_constant_assumptions())

    assert math.isclose(result["terminal_value"], 206.0, rel_tol=1e-9)
    assert math.isclose(result["present_value_terminal_value"], 127.9097925501859, rel_tol=1e-9)


def test_dcf_enterprise_value_calculation_is_correct() -> None:
    result = run_fcff_dcf(build_constant_assumptions())

    assert math.isclose(result["enterprise_value"], 180.98080732190417, rel_tol=1e-9)


def test_dcf_equity_value_calculation_is_correct() -> None:
    result = run_fcff_dcf(build_constant_assumptions())

    assert math.isclose(result["equity_value"], 195.98080732190417, rel_tol=1e-9)


def test_dcf_implied_value_per_share_is_correct() -> None:
    result = run_fcff_dcf(build_constant_assumptions())

    assert math.isclose(result["implied_value_per_share"], 19.598080732190418, rel_tol=1e-9)


def test_dcf_fails_when_wacc_is_not_above_terminal_growth() -> None:
    assumptions = build_growth_assumptions()
    assumptions["wacc"] = 0.03
    assumptions["terminal_growth_rate"] = 0.03

    with pytest.raises(ValueError, match="wacc must be greater than terminal_growth_rate"):
        DCFInputs.from_mapping(assumptions)


def test_dcf_fails_when_revenue_0_is_not_positive() -> None:
    assumptions = build_growth_assumptions()
    assumptions["revenue_0"] = 0.0

    with pytest.raises(ValueError, match="revenue_0 must be > 0"):
        DCFInputs.from_mapping(assumptions)


def test_dcf_fails_when_shares_outstanding_is_not_positive() -> None:
    assumptions = build_growth_assumptions()
    assumptions["shares_outstanding"] = 0.0

    with pytest.raises(ValueError, match="shares_outstanding must be > 0"):
        DCFInputs.from_mapping(assumptions)
