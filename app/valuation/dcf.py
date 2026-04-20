from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


FORECAST_YEARS = 5


@dataclass(frozen=True)
class DCFInputs:
    """Validated V1 FCFF DCF assumptions."""

    ticker: str
    company_name: str
    revenue_0: float
    ebit_margin: float
    tax_rate: float
    da_percent_revenue: float
    capex_percent_revenue: float
    nwc_percent_revenue: float
    revenue_growth_year_1: float
    revenue_growth_year_2: float
    revenue_growth_year_3: float
    revenue_growth_year_4: float
    revenue_growth_year_5: float
    wacc: float
    terminal_growth_rate: float
    cash_and_equivalents: float
    total_debt: float
    shares_outstanding: float

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any]) -> DCFInputs:
        """Parse, normalize, and validate a DCF input payload."""
        required_fields = [
            "ticker",
            "company_name",
            "revenue_0",
            "ebit_margin",
            "tax_rate",
            "da_percent_revenue",
            "capex_percent_revenue",
            "nwc_percent_revenue",
            "revenue_growth_year_1",
            "revenue_growth_year_2",
            "revenue_growth_year_3",
            "revenue_growth_year_4",
            "revenue_growth_year_5",
            "wacc",
            "terminal_growth_rate",
            "cash_and_equivalents",
            "total_debt",
            "shares_outstanding",
        ]
        missing_fields = [field_name for field_name in required_fields if field_name not in payload]
        if missing_fields:
            raise ValueError(
                "Missing required DCF input field(s): " + ", ".join(sorted(missing_fields))
            )

        assumptions = cls(
            ticker=_parse_required_string(payload["ticker"], "ticker"),
            company_name=_parse_required_string(payload["company_name"], "company_name"),
            revenue_0=_parse_float(payload["revenue_0"], "revenue_0"),
            ebit_margin=_parse_float(payload["ebit_margin"], "ebit_margin"),
            tax_rate=_parse_float(payload["tax_rate"], "tax_rate"),
            da_percent_revenue=_parse_float(
                payload["da_percent_revenue"],
                "da_percent_revenue",
            ),
            capex_percent_revenue=_parse_float(
                payload["capex_percent_revenue"],
                "capex_percent_revenue",
            ),
            nwc_percent_revenue=_parse_float(
                payload["nwc_percent_revenue"],
                "nwc_percent_revenue",
            ),
            revenue_growth_year_1=_parse_float(
                payload["revenue_growth_year_1"],
                "revenue_growth_year_1",
            ),
            revenue_growth_year_2=_parse_float(
                payload["revenue_growth_year_2"],
                "revenue_growth_year_2",
            ),
            revenue_growth_year_3=_parse_float(
                payload["revenue_growth_year_3"],
                "revenue_growth_year_3",
            ),
            revenue_growth_year_4=_parse_float(
                payload["revenue_growth_year_4"],
                "revenue_growth_year_4",
            ),
            revenue_growth_year_5=_parse_float(
                payload["revenue_growth_year_5"],
                "revenue_growth_year_5",
            ),
            wacc=_parse_float(payload["wacc"], "wacc"),
            terminal_growth_rate=_parse_float(
                payload["terminal_growth_rate"],
                "terminal_growth_rate",
            ),
            cash_and_equivalents=_parse_float(
                payload["cash_and_equivalents"],
                "cash_and_equivalents",
            ),
            total_debt=_parse_float(payload["total_debt"], "total_debt"),
            shares_outstanding=_parse_float(
                payload["shares_outstanding"],
                "shares_outstanding",
            ),
        )
        validate_dcf_inputs(assumptions)
        return assumptions

    @property
    def revenue_growth_rates(self) -> list[float]:
        """Return the ordered five-year revenue growth assumptions."""
        return [
            self.revenue_growth_year_1,
            self.revenue_growth_year_2,
            self.revenue_growth_year_3,
            self.revenue_growth_year_4,
            self.revenue_growth_year_5,
        ]


@dataclass(frozen=True)
class DCFForecastRow:
    """One year of the explicit FCFF forecast."""

    year: int
    revenue: float
    ebit: float
    nopat: float
    da: float
    capex: float
    nwc: float
    delta_nwc: float
    fcff: float
    present_value_fcff: float

    def to_dict(self) -> dict[str, float | int]:
        """Convert the forecast row to a dictionary for UI and CLI output."""
        return {
            "year": self.year,
            "revenue": self.revenue,
            "ebit": self.ebit,
            "nopat": self.nopat,
            "da": self.da,
            "capex": self.capex,
            "nwc": self.nwc,
            "delta_nwc": self.delta_nwc,
            "fcff": self.fcff,
            "present_value_fcff": self.present_value_fcff,
        }


def run_fcff_dcf(inputs: DCFInputs | Mapping[str, Any]) -> dict[str, Any]:
    """Run the V1 single-company FCFF DCF and return a canonical result dictionary."""
    assumptions = inputs if isinstance(inputs, DCFInputs) else DCFInputs.from_mapping(inputs)

    forecast_rows = build_forecast_rows(assumptions)
    terminal_value = compute_terminal_value(
        last_fcff=forecast_rows[-1].fcff,
        wacc=assumptions.wacc,
        terminal_growth_rate=assumptions.terminal_growth_rate,
    )
    present_value_terminal_value = discount_cash_flow(
        amount=terminal_value,
        discount_rate=assumptions.wacc,
        year=FORECAST_YEARS,
    )
    enterprise_value = sum(row.present_value_fcff for row in forecast_rows) + present_value_terminal_value
    equity_value = enterprise_value + assumptions.cash_and_equivalents - assumptions.total_debt
    implied_value_per_share = equity_value / assumptions.shares_outstanding

    return {
        "ticker": assumptions.ticker,
        "company_name": assumptions.company_name,
        "forecast_rows": [row.to_dict() for row in forecast_rows],
        "terminal_value": terminal_value,
        "present_value_terminal_value": present_value_terminal_value,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "implied_value_per_share": implied_value_per_share,
    }


def build_forecast_rows(inputs: DCFInputs) -> list[DCFForecastRow]:
    """Build the five-year explicit FCFF forecast table."""
    previous_revenue = inputs.revenue_0
    previous_nwc = inputs.revenue_0 * inputs.nwc_percent_revenue
    forecast_rows: list[DCFForecastRow] = []

    for year, revenue_growth_rate in enumerate(inputs.revenue_growth_rates, start=1):
        revenue = previous_revenue * (1.0 + revenue_growth_rate)
        ebit = revenue * inputs.ebit_margin
        nopat = ebit * (1.0 - inputs.tax_rate)
        da = revenue * inputs.da_percent_revenue
        capex = revenue * inputs.capex_percent_revenue
        nwc = revenue * inputs.nwc_percent_revenue
        delta_nwc = nwc - previous_nwc
        fcff = nopat + da - capex - delta_nwc
        present_value_fcff = discount_cash_flow(
            amount=fcff,
            discount_rate=inputs.wacc,
            year=year,
        )

        forecast_rows.append(
            DCFForecastRow(
                year=year,
                revenue=revenue,
                ebit=ebit,
                nopat=nopat,
                da=da,
                capex=capex,
                nwc=nwc,
                delta_nwc=delta_nwc,
                fcff=fcff,
                present_value_fcff=present_value_fcff,
            )
        )

        previous_revenue = revenue
        previous_nwc = nwc

    return forecast_rows


def compute_terminal_value(
    last_fcff: float,
    wacc: float,
    terminal_growth_rate: float,
) -> float:
    """Compute the perpetual-growth terminal value from the final explicit FCFF."""
    if wacc <= terminal_growth_rate:
        raise ValueError("wacc must be greater than terminal_growth_rate.")

    fcff_next_year = last_fcff * (1.0 + terminal_growth_rate)
    return fcff_next_year / (wacc - terminal_growth_rate)


def discount_cash_flow(amount: float, discount_rate: float, year: int) -> float:
    """Discount a future cash flow back to present value."""
    return amount / ((1.0 + discount_rate) ** year)


def validate_dcf_inputs(inputs: DCFInputs) -> None:
    """Validate DCF assumptions against the documented V1 rules."""
    if inputs.revenue_0 <= 0:
        raise ValueError("revenue_0 must be > 0.")

    if inputs.shares_outstanding <= 0:
        raise ValueError("shares_outstanding must be > 0.")

    if inputs.wacc <= inputs.terminal_growth_rate:
        raise ValueError("wacc must be greater than terminal_growth_rate.")

    if inputs.cash_and_equivalents < 0:
        raise ValueError("cash_and_equivalents must be >= 0.")

    if inputs.total_debt < 0:
        raise ValueError("total_debt must be >= 0.")

    _validate_percentage(
        field_name="ebit_margin",
        value=inputs.ebit_margin,
        lower_bound=-1.0,
        upper_bound=1.0,
        lower_inclusive=True,
        upper_inclusive=True,
    )
    _validate_percentage(
        field_name="tax_rate",
        value=inputs.tax_rate,
        lower_bound=0.0,
        upper_bound=1.0,
        lower_inclusive=True,
        upper_inclusive=True,
    )
    _validate_percentage(
        field_name="da_percent_revenue",
        value=inputs.da_percent_revenue,
        lower_bound=0.0,
        upper_bound=1.0,
        lower_inclusive=True,
        upper_inclusive=True,
    )
    _validate_percentage(
        field_name="capex_percent_revenue",
        value=inputs.capex_percent_revenue,
        lower_bound=0.0,
        upper_bound=1.0,
        lower_inclusive=True,
        upper_inclusive=True,
    )
    _validate_percentage(
        field_name="nwc_percent_revenue",
        value=inputs.nwc_percent_revenue,
        lower_bound=-1.0,
        upper_bound=1.0,
        lower_inclusive=True,
        upper_inclusive=True,
    )

    for year, revenue_growth_rate in enumerate(inputs.revenue_growth_rates, start=1):
        _validate_percentage(
            field_name=f"revenue_growth_year_{year}",
            value=revenue_growth_rate,
            lower_bound=-1.0,
            upper_bound=1.0,
            lower_inclusive=False,
            upper_inclusive=True,
        )

    _validate_percentage(
        field_name="wacc",
        value=inputs.wacc,
        lower_bound=0.0,
        upper_bound=1.0,
        lower_inclusive=False,
        upper_inclusive=False,
    )
    _validate_percentage(
        field_name="terminal_growth_rate",
        value=inputs.terminal_growth_rate,
        lower_bound=-1.0,
        upper_bound=1.0,
        lower_inclusive=False,
        upper_inclusive=False,
    )


def _parse_required_string(value: Any, field_name: str) -> str:
    """Parse and validate a required non-empty string field."""
    normalized = str(value).strip()
    if not normalized:
        raise ValueError(f"{field_name} is required.")
    return normalized


def _parse_float(value: Any, field_name: str) -> float:
    """Parse a numeric assumption into a float."""
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a numeric value.") from exc


def _validate_percentage(
    field_name: str,
    value: float,
    lower_bound: float,
    upper_bound: float,
    lower_inclusive: bool,
    upper_inclusive: bool,
) -> None:
    """Validate a decimal assumption against explicit V1 bounds."""
    lower_ok = value >= lower_bound if lower_inclusive else value > lower_bound
    upper_ok = value <= upper_bound if upper_inclusive else value < upper_bound
    if lower_ok and upper_ok:
        return

    lower_operator = ">=" if lower_inclusive else ">"
    upper_operator = "<=" if upper_inclusive else "<"
    raise ValueError(
        f"{field_name} must satisfy {lower_operator} {lower_bound} and "
        f"{upper_operator} {upper_bound}."
    )
