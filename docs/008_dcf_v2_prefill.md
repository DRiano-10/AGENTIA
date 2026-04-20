# DCF Prefill Methodology — Finance Portfolio Analysis MVP (V2)



## 1. Purpose



This document defines the DCF prefill methodology for V2.



Its purpose is to ensure that:

- API-derived financial inputs are normalized consistently,

- DCF prefill remains transparent,

- the current DCF V1 engine is preserved,

- historical data extraction is separated from valuation assumptions,

- implementation can be delegated without ambiguity.



If implementation conflicts with this document, this document takes precedence.



---



## 2. Scope



V2 prefill supports:

- one company at a time

- ticker-based prefill

- deriving base historical DCF inputs from external financial statement data

- merging API-derived historical inputs with user-edited forward assumptions



V2 prefill does not support:

- automatic final valuation without user review

- filing parsing from raw SEC text

- scenario trees

- Monte Carlo

- comparables

- automatic WACC estimation

- AI-generated forecasting assumptions

- multi-company batch DCF workflows



---



## 3. Core Design Principle



V2 prefill does **not** replace the DCF engine.



The architecture must remain:



1. fetch and normalize historical financial data

2. derive a DCF-compatible assumptions payload

3. let the user review and edit assumptions

4. pass the final assumptions payload into the existing V1 DCF engine



### Rule

The current DCF engine in `app/valuation/dcf.py` remains the valuation source of truth.



---



## 4. Separation of Responsibilities



### 4.1 Historical Inputs

The provider/prefill layer may derive:

- revenue_0

- ebit_margin

- tax_rate

- da_percent_revenue

- capex_percent_revenue

- nwc_percent_revenue

- cash_and_equivalents

- total_debt

- shares_outstanding



### 4.2 Forward Assumptions

The user remains responsible for:

- revenue_growth_year_1

- revenue_growth_year_2

- revenue_growth_year_3

- revenue_growth_year_4

- revenue_growth_year_5

- wacc

- terminal_growth_rate



### Optional user overrides

The user may also override:

- ebit_margin

- tax_rate

- da_percent_revenue

- capex_percent_revenue

- nwc_percent_revenue



---



## 5. Data Source Philosophy



The provider must return normalized financial statement values, not raw API-specific payloads.



### Rule

No raw provider field names should leak into the DCF UI or service layer.



The provider layer must map external source fields into canonical internal names.



---




## 6. Canonical Prefill Output




The DCF prefill service must return a payload shaped like this:



```python

{

    "ticker": "MSFT",

    "company_name": "Microsoft Corporation",

    "revenue_0": ...,

    "ebit_margin": ...,

    "tax_rate": ...,

    "da_percent_revenue": ...,

    "capex_percent_revenue": ...,

    "nwc_percent_revenue": ...,

    "cash_and_equivalents": ...,

    "total_debt": ...,

    "shares_outstanding": ...

}
```
---
This payload must be directly compatible with the existing DCF V1 service after user-supplied forward assumptions are added.

## 7.Historical Period Selection

V2 prefill should use the most recent annual financial statement data by default.

Rule

Do not mix:

annual and quarterly data
TTM and annual data
values from different reporting bases
V2 should prefer consistency over recency.

Default

Use the latest complete fiscal-year dataset available from the source.

---

## 8. Derivation Rules

8.1 Revenue

[
revenue_0 = Revenue_{latest\ annual}
]

8.2 EBIT Margin

If EBIT or operating income is available:

[
ebit_margin = \frac{EBIT}{Revenue}
]

If EBIT is not directly available but operating income is equivalent in the chosen source, it may be used as the EBIT proxy.

Rule

This choice must be documented explicitly in code comments or provider docs.

8.3 Tax Rate

If pretax income and tax expense are available:

[
tax_rate = \frac{TaxExpense}{PretaxIncome}
]

If this calculation is unstable, invalid, or unavailable:

fall back to a safe default policy
or leave the field missing and require user input
Rule

Do not silently invent a company-specific tax rate without traceability.

8.4 D&A as Percent of Revenue

[
da_percent_revenue = \frac{D&A}{Revenue}
]

8.5 Capex as Percent of Revenue

[
capex_percent_revenue = \frac{Capex}{Revenue}
]

If the source reports capex as a negative cash flow, convert it to a positive magnitude before deriving the ratio.

8.6 NWC as Percent of Revenue

Use:

[
NWC = OperatingCurrentAssets - OperatingCurrentLiabilities
]

Then:

[
nwc_percent_revenue = \frac{NWC}{Revenue}
]

Rule

Cash and short-term debt should not be mixed into operating NWC if the source allows separation.

If clean operating breakdown is unavailable

A simplified fallback may be used, but it must be clearly documented.

8.7 Cash and Equivalents

Use the latest available cash and cash equivalents balance.

8.8 Total Debt

Use the latest available:

short-term debt
long-term debt
and combine them as needed:

[
total_debt = short_term_debt + long_term_debt
]

8.9 Shares Outstanding

Use the latest diluted or weighted-average diluted shares if available and clearly documented.

If the source provides only one consistent share count field, use that and document the choice.

---

## 9. Missing Data Policy

If a required historical input cannot be derived reliably, the prefill result must do one of the following:

return the field as missing and require user input
or fail clearly with a useful message
Rule

Do not silently fabricate missing financial inputs.

---

## 10. Validation Rules

The prefill service must validate:

revenue_0 > 0
shares_outstanding > 0 if available
ratios are numeric
ratios are within reasonable bounds
no mixed-period inconsistencies are present in the selected dataset
The prefill service should surface:

missing fields
fallback usage
assumptions that need manual review


## 11. Explainability Requirements

The prefill result should include metadata indicating:

source used
fiscal year used
whether any fallback logic was applied
which fields were derived directly
which fields require user confirmation
Example metadata

{

    "source": "...",

    "fiscal_year": 2025,

    "fallbacks_used": [...],

    "missing_fields": [...],

    "review_flags": [...]

}

---

## 12. UI Philosophy for V2

The DCF UI should not auto-run final valuation immediately after prefill.

The correct flow is:

enter ticker
prefill historical inputs
review/edit assumptions
run DCF
Rule

Prefill is advisory and editable, not authoritative.

---

## 13. Explicitly Excluded from V2

Do not include:

automatic growth forecasting
automatic WACC estimation
market sentiment overlays
LLM-generated valuation assumptions
auto-scenario generation
automatic company-quality scoring
direct final-price recommendation labels
---

##  14. Interpretation Philosophy

V2 prefill improves speed, not truth.

The user must understand:

the API provides historical raw material,
the DCF still depends on judgment,
forward assumptions remain the real driver of valuation quality.
The system should optimize for:

transparency
traceability
auditability
consistency
not for:

automation theater
hidden assumptions
black-box valuation