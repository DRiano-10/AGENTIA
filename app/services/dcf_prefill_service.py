from __future__ import annotations

from typing import Any

from app.providers.alpha_vantage_fundamentals_provider import (
    AlphaVantageFundamentalsProvider,
    AlphaVantageFundamentalsSnapshot,
)


class DCFPrefillService:
    """Build a DCF V1-compatible historical prefill payload from normalized fundamentals."""

    def __init__(
        self,
        provider: AlphaVantageFundamentalsProvider | None = None,
    ) -> None:
        self.provider = provider or AlphaVantageFundamentalsProvider()

    def build_prefill(self, ticker: str) -> dict[str, Any]:
        """Fetch normalized fundamentals and derive a DCF-compatible payload."""
        snapshot = self.provider.fetch_fundamentals_snapshot(ticker)

        payload: dict[str, Any] = {
            "ticker": snapshot.ticker,
            "company_name": snapshot.company_name or snapshot.ticker,
            "revenue_0": None,
            "ebit_margin": None,
            "tax_rate": None,
            "da_percent_revenue": None,
            "capex_percent_revenue": None,
            "nwc_percent_revenue": None,
            "cash_and_equivalents": None,
            "total_debt": None,
            "shares_outstanding": None,
        }
        missing_fields: list[str] = []
        fallbacks_used = list(snapshot.normalization_notes)
        review_flags: list[str] = []

        revenue_0 = snapshot.revenue
        if revenue_0 is None or revenue_0 <= 0:
            raise ValueError(
                f"Unable to derive a usable DCF prefill payload for {snapshot.ticker} because "
                "the latest annual revenue is missing or invalid."
            )
        payload["revenue_0"] = revenue_0

        payload["ebit_margin"] = _derive_ebit_margin(
            snapshot,
            revenue_0,
            missing_fields,
            fallbacks_used,
            review_flags,
        )
        payload["tax_rate"] = _derive_tax_rate(snapshot, missing_fields, review_flags)
        payload["da_percent_revenue"] = _derive_simple_ratio(
            numerator=snapshot.depreciation_and_amortization,
            revenue_0=revenue_0,
            field_name="da_percent_revenue",
            missing_fields=missing_fields,
            review_flags=review_flags,
            lower_bound=0.0,
            upper_bound=1.0,
        )
        payload["capex_percent_revenue"] = _derive_capex_percent_revenue(
            snapshot,
            revenue_0,
            missing_fields,
            fallbacks_used,
            review_flags,
        )
        payload["nwc_percent_revenue"] = _derive_nwc_percent_revenue(
            snapshot,
            revenue_0,
            missing_fields,
            fallbacks_used,
            review_flags,
        )
        payload["cash_and_equivalents"] = _derive_non_negative_balance(
            value=snapshot.cash_and_equivalents,
            field_name="cash_and_equivalents",
            missing_fields=missing_fields,
            review_flags=review_flags,
        )
        payload["total_debt"] = _derive_total_debt(
            snapshot,
            missing_fields,
            fallbacks_used,
            review_flags,
        )
        payload["shares_outstanding"] = _derive_positive_balance(
            value=snapshot.shares_outstanding,
            field_name="shares_outstanding",
            missing_fields=missing_fields,
            review_flags=review_flags,
        )

        return {
            "payload": payload,
            "source": snapshot.source,
            "fiscal_year": snapshot.fiscal_year,
            "missing_fields": sorted(set(missing_fields)),
            "fallbacks_used": fallbacks_used,
            "review_flags": review_flags,
        }


def _derive_ebit_margin(
    snapshot: AlphaVantageFundamentalsSnapshot,
    revenue_0: float,
    missing_fields: list[str],
    fallbacks_used: list[str],
    review_flags: list[str],
) -> float | None:
    """Derive EBIT margin from EBIT or a documented operating income proxy."""
    numerator = snapshot.ebit
    if numerator is None and snapshot.operating_income is not None:
        numerator = snapshot.operating_income
        fallbacks_used.append(
            "ebit_margin used operating income as an EBIT proxy because EBIT was unavailable."
        )

    if numerator is None:
        missing_fields.append("ebit_margin")
        review_flags.append(
            "ebit_margin requires manual review because no usable EBIT or operating income "
            "value was available."
        )
        return None

    ratio = numerator / revenue_0
    if _is_within_bounds(ratio, lower_bound=-1.0, upper_bound=1.0):
        return ratio

    missing_fields.append("ebit_margin")
    review_flags.append(
        "ebit_margin was derived but fell outside the supported V1 bounds and requires "
        "manual input."
    )
    return None


def _derive_tax_rate(
    snapshot: AlphaVantageFundamentalsSnapshot,
    missing_fields: list[str],
    review_flags: list[str],
) -> float | None:
    """Derive tax rate from tax expense and pretax income when the ratio is reliable."""
    if snapshot.pretax_income is None or snapshot.tax_expense is None:
        missing_fields.append("tax_rate")
        review_flags.append(
            "tax_rate requires manual review because pretax income or tax expense was missing."
        )
        return None

    if snapshot.pretax_income <= 0:
        missing_fields.append("tax_rate")
        review_flags.append(
            "tax_rate requires manual review because pretax income was non-positive, making "
            "the historical tax-rate proxy unreliable."
        )
        return None

    ratio = snapshot.tax_expense / snapshot.pretax_income
    if _is_within_bounds(ratio, lower_bound=0.0, upper_bound=1.0):
        return ratio

    missing_fields.append("tax_rate")
    review_flags.append(
        "tax_rate was derived but fell outside the supported V1 bounds and requires manual "
        "input."
    )
    return None


def _derive_simple_ratio(
    numerator: float | None,
    revenue_0: float,
    field_name: str,
    missing_fields: list[str],
    review_flags: list[str],
    lower_bound: float,
    upper_bound: float,
) -> float | None:
    """Derive a simple revenue-based ratio when the source value is present and valid."""
    if numerator is None:
        missing_fields.append(field_name)
        review_flags.append(
            f"{field_name} requires manual review because the source historical value was "
            "missing."
        )
        return None

    ratio = numerator / revenue_0
    if _is_within_bounds(ratio, lower_bound=lower_bound, upper_bound=upper_bound):
        return ratio

    missing_fields.append(field_name)
    review_flags.append(
        f"{field_name} was derived but fell outside the supported V1 bounds and requires "
        "manual input."
    )
    return None


def _derive_capex_percent_revenue(
    snapshot: AlphaVantageFundamentalsSnapshot,
    revenue_0: float,
    missing_fields: list[str],
    fallbacks_used: list[str],
    review_flags: list[str],
) -> float | None:
    """Derive capex as a positive revenue-based ratio from cash flow history."""
    capex = snapshot.capital_expenditures
    if capex is None:
        missing_fields.append("capex_percent_revenue")
        review_flags.append(
            "capex_percent_revenue requires manual review because capital expenditures were "
            "missing."
        )
        return None

    if capex < 0:
        fallbacks_used.append(
            "capex_percent_revenue converted a negative cash-flow capex value into a positive "
            "magnitude before deriving the ratio."
        )

    ratio = abs(capex) / revenue_0
    if _is_within_bounds(ratio, lower_bound=0.0, upper_bound=1.0):
        return ratio

    missing_fields.append("capex_percent_revenue")
    review_flags.append(
        "capex_percent_revenue was derived but fell outside the supported V1 bounds and "
        "requires manual input."
    )
    return None


def _derive_nwc_percent_revenue(
    snapshot: AlphaVantageFundamentalsSnapshot,
    revenue_0: float,
    missing_fields: list[str],
    fallbacks_used: list[str],
    review_flags: list[str],
) -> float | None:
    """Derive NWC as a simplified revenue-based proxy from the balance sheet."""
    total_current_assets = snapshot.total_current_assets
    total_current_liabilities = snapshot.total_current_liabilities
    if total_current_assets is None or total_current_liabilities is None:
        missing_fields.append("nwc_percent_revenue")
        review_flags.append(
            "nwc_percent_revenue requires manual review because current asset or current "
            "liability balances were missing."
        )
        return None

    current_debt = snapshot.current_debt
    if current_debt is None:
        current_debt = snapshot.short_term_debt

    if snapshot.cash_and_equivalents is not None and current_debt is not None:
        # Alpha Vantage does not expose a clean operating current-asset/liability breakout,
        # so V2 uses the documented simplified proxy based on total current balances less
        # cash and current debt when those pieces are available.
        operating_nwc = (
            total_current_assets
            - snapshot.cash_and_equivalents
            - (total_current_liabilities - current_debt)
        )
        fallbacks_used.append(
            "nwc_percent_revenue used a simplified operating working-capital proxy based on "
            "total current balances less cash and current debt."
        )
    else:
        operating_nwc = total_current_assets - total_current_liabilities
        fallbacks_used.append(
            "nwc_percent_revenue used total current assets minus total current liabilities "
            "because a clean operating working-capital breakdown was unavailable."
        )
        review_flags.append(
            "nwc_percent_revenue uses a simplified current-balance-sheet proxy and should be "
            "reviewed manually."
        )

    ratio = operating_nwc / revenue_0
    if _is_within_bounds(ratio, lower_bound=-1.0, upper_bound=1.0):
        return ratio

    missing_fields.append("nwc_percent_revenue")
    review_flags.append(
        "nwc_percent_revenue was derived but fell outside the supported V1 bounds and "
        "requires manual input."
    )
    return None


def _derive_non_negative_balance(
    value: float | None,
    field_name: str,
    missing_fields: list[str],
    review_flags: list[str],
) -> float | None:
    """Return a non-negative balance or mark the field as missing."""
    if value is None:
        missing_fields.append(field_name)
        review_flags.append(f"{field_name} requires manual review because it was missing.")
        return None

    if value >= 0:
        return value

    missing_fields.append(field_name)
    review_flags.append(
        f"{field_name} was negative in the source data and requires manual input."
    )
    return None


def _derive_total_debt(
    snapshot: AlphaVantageFundamentalsSnapshot,
    missing_fields: list[str],
    fallbacks_used: list[str],
    review_flags: list[str],
) -> float | None:
    """Derive total debt from short-term and long-term debt balances when available."""
    short_term_debt = snapshot.short_term_debt
    long_term_debt = snapshot.long_term_debt
    if short_term_debt is not None and long_term_debt is not None:
        total_debt = short_term_debt + long_term_debt
        if total_debt >= 0:
            return total_debt

    if snapshot.combined_total_debt is not None and snapshot.combined_total_debt >= 0:
        fallbacks_used.append(
            "total_debt used a combined reported debt balance because separate short-term and "
            "long-term debt components were unavailable."
        )
        return snapshot.combined_total_debt

    missing_fields.append("total_debt")
    review_flags.append(
        "total_debt requires manual review because a usable debt balance could not be derived."
    )
    return None


def _derive_positive_balance(
    value: float | None,
    field_name: str,
    missing_fields: list[str],
    review_flags: list[str],
) -> float | None:
    """Return a positive balance or mark the field as missing."""
    if value is None:
        missing_fields.append(field_name)
        review_flags.append(f"{field_name} requires manual review because it was missing.")
        return None

    if value > 0:
        return value

    missing_fields.append(field_name)
    review_flags.append(
        f"{field_name} was non-positive in the source data and requires manual input."
    )
    return None


def _is_within_bounds(value: float, lower_bound: float, upper_bound: float) -> bool:
    """Return whether a derived decimal falls within explicit inclusive bounds."""
    return lower_bound <= value <= upper_bound
