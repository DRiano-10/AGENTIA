# DCF Methodology — Finance Portfolio Analysis MVP (V1)

## 1. Purpose

This document defines the valuation methodology for the DCF module in V1.

Its purpose is to ensure that:
- the DCF is built on an explicit and reproducible framework,
- assumptions are visible and user-controlled,
- historical data and forecast logic remain separated,
- valuation outputs are interpretable and auditable,
- the system does not produce false precision through opaque automation.

If implementation conflicts with this document, this document takes precedence.

---

## 2. Scope of the DCF Module

### 2.1 Supported Valuation Framework
V1 supports:
- FCFF-based DCF only

V1 does not support:
- FCFE-based DCF
- dividend discount model
- residual income model
- sum-of-the-parts valuation
- LBO valuation
- relative valuation as a primary engine

### 2.2 Supported Asset Types
The DCF module in V1 supports:
- eligible U.S. operating companies

The DCF module in V1 does not support:
- ETFs
- benchmarks such as `SPY` or `QQQ`
- crypto assets
- non-U.S. equities
- companies with insufficient financial data
- financial institutions unless explicitly added later

### 2.3 Role of the Module
The V1 DCF module is intended to:
- provide a structured valuation workflow,
- support analyst-driven assumptions,
- produce base / bull / bear valuation outputs,
- expose the sensitivity of valuation to key assumptions.

It is not intended to:
- fully automate investment decisions,
- infer a complete thesis,
- replace analyst judgment.

---

## 3. Conceptual Framework

The valuation model in V1 is based on:

\[
Enterprise\ Value = \sum_{t=1}^{N} \frac{FCFF_t}{(1 + WACC)^t} + \frac{TV_N}{(1 + WACC)^N}
\]

Where:
- \(FCFF_t\) = forecast free cash flow to the firm in year \(t\)
- \(WACC\) = weighted average cost of capital
- \(TV_N\) = terminal value at forecast horizon \(N\)

Then:

\[
Equity\ Value = Enterprise\ Value - Net\ Debt
\]

And:

\[
Value\ Per\ Share = \frac{Equity\ Value}{Diluted\ Shares\ Outstanding}
\]

---

## 4. Historical Data Requirements

## 4.1 Minimum Historical Data
The DCF should only run when sufficient annual financial data exists.

Recommended V1 minimum:
- at least 3 historical annual periods
- preferred: 5 historical annual periods

### Required Historical Inputs
Where available and sufficiently reliable, the module should use:
- revenue
- EBIT or operating income
- tax expense or effective tax proxy
- depreciation and amortization
- capital expenditures
- current assets
- current liabilities
- cash and equivalents
- total debt
- diluted shares outstanding

### Rule
If required line items for the chosen forecast logic are missing, the system must fail clearly instead of imputing aggressive assumptions silently.

---

## 5. Forecast Horizon

### 5.1 Default Horizon
Default explicit forecast horizon in V1:
- 5 years

### 5.2 User Control
The forecast horizon should be user-configurable, but bounded to a practical range.

Recommended supported range:
- minimum: 3 years
- maximum: 10 years

### Rule
The default UI experience in V1 should center around 5 years to avoid overengineering long-horizon assumptions.

---

## 6. Core Forecast Logic

## 6.1 Revenue Forecast

Revenue for each forecast year is projected from the prior year using user-controlled growth assumptions:

\[
Revenue_t = Revenue_{t-1} \times (1 + g_t)
\]

Where:
- \(g_t\) = revenue growth assumption for year \(t\)

### V1 Convention
The user must be able to specify:
- base case growth path
- bull case growth path
- bear case growth path

### Rule
The system must not invent growth assumptions from headlines or narrative text.

---

## 6.2 Operating Profit Forecast

Operating profit should be forecast from revenue and operating margin:

\[
EBIT_t = Revenue_t \times Margin_t
\]

Where:
- \(Margin_t\) = operating margin assumption for year \(t\)

### V1 Convention
The user controls the margin path explicitly.

If only operating income is available historically and not EBIT:
- operating income may be used as a practical proxy if documented

---

## 6.3 Tax Treatment

After-tax operating profit is:

\[
NOPAT_t = EBIT_t \times (1 - TaxRate_t)
\]

Where:
- \(TaxRate_t\) = effective tax rate assumption

### V1 Convention
Tax rate may be:
- user-entered directly, or
- initialized from a historical effective tax estimate and then adjusted manually

### Rule
The system must expose the tax rate used in each scenario.

---

## 6.4 Depreciation and Amortization Forecast

V1 should use a simple forecast rule for D\&A.

Recommended default:

\[
D\&A_t = Revenue_t \times da\_margin_t
\]

Where:
- \(da\_margin_t\) = depreciation and amortization as a percentage of revenue

Alternative implementation allowed:
- D\&A as a percentage of historical PP\&E, if clearly documented

### V1 Principle
Prefer simpler, transparent forecasting over pseudo-precision.

---

## 6.5 Capital Expenditure Forecast

Recommended default:

\[
Capex_t = Revenue_t \times capex\_margin_t
\]

Where:
- \(capex\_margin_t\) = capital expenditures as a percentage of revenue

### Rule
The capex forecast must be explicit and scenario-dependent.

---

## 6.6 Net Working Capital Forecast

Let:

\[
NWC_t = CurrentAssets_t - CurrentLiabilities_t
\]

Then:

\[
\Delta NWC_t = NWC_t - NWC_{t-1}
\]

Recommended V1 simplification:
- forecast NWC as a percentage of revenue, then derive change in NWC

\[
NWC_t = Revenue_t \times nwc\_margin_t
\]

\[
\Delta NWC_t = NWC_t - NWC_{t-1}
\]

### Rule
The model must use change in NWC, not the full stock, inside FCFF.

---

## 7. FCFF Definition

V1 canonical FCFF formula:

\[
FCFF_t = NOPAT_t + D\&A_t - Capex_t - \Delta NWC_t
\]

Expanded form:

\[
FCFF_t = EBIT_t(1-TaxRate_t) + D\&A_t - Capex_t - \Delta NWC_t
\]

### Rule
This formula is the canonical one for V1.
No alternative FCFF definition should be used unless the methodology document is updated first.

---

## 8. WACC Methodology

## 8.1 Role of WACC
WACC is the discount rate applied to FCFF:

\[
WACC = \frac{E}{D+E}K_e + \frac{D}{D+E}K_d(1-T)
\]

Where:
- \(E\) = market value of equity
- \(D\) = market value of debt
- \(K_e\) = cost of equity
- \(K_d\) = pre-tax cost of debt
- \(T\) = tax rate

## 8.2 V1 Practical Rule
WACC in V1 should be user-controlled.

The system may optionally provide a helper estimate, but the final applied WACC should be:
- visible
- editable
- scenario-specific if desired

### Why
A fake “automatic WACC” is worse than a transparent manual assumption.

---

## 8.3 Cost of Equity Helper (Optional)
If a helper is implemented, it may use CAPM:

\[
K_e = R_f + \beta (ERP)
\]

Where:
- \(R_f\) = risk-free rate
- \(\beta\) = beta estimate
- \(ERP\) = equity risk premium

### Rule
Any CAPM-based helper is optional in V1 and must not hide the final chosen WACC.

---

## 8.4 Cost of Debt Helper (Optional)
If available, a rough helper may use:
- interest expense / average debt, or
- user input

### Rule
This helper is optional and should not create fake precision when debt data is weak.

---

## 9. Terminal Value Methodology

## 9.1 Canonical Terminal Value Formula
V1 uses the Gordon Growth approach:

\[
TV_N = \frac{FCFF_{N+1}}{WACC - g}
\]

Where:
- \(FCFF_{N+1}\) = first FCFF after the explicit forecast horizon
- \(g\) = terminal growth rate

And:

\[
FCFF_{N+1} = FCFF_N \times (1 + g)
\]

### Rule
This is the canonical terminal value method for V1.

### Restriction
The model must reject or block cases where:

\[
g \geq WACC
\]

because the formula becomes invalid or economically nonsensical.

---

## 9.2 Terminal Growth Assumption
Terminal growth must be:
- explicit
- user-controlled
- conservative by default

Recommended practical V1 range:
- 1% to 4%

### Rule
The UI should warn when the user enters a terminal growth rate that is unusually aggressive.

---

## 10. Enterprise Value to Equity Value Bridge

## 10.1 Net Debt Definition

\[
NetDebt = TotalDebt - CashAndEquivalents
\]

### Rule
If net cash exists, this value may be negative.

---

## 10.2 Equity Value

\[
EquityValue = EnterpriseValue - NetDebt
\]

### Rule
If other adjustments are not modeled in V1, the bridge must say so clearly.

V1 does not require:
- minority interest adjustments
- pension adjustments
- lease normalization
- non-operating asset decomposition

---

## 10.3 Value Per Share

\[
ValuePerShare = \frac{EquityValue}{DilutedSharesOutstanding}
\]

### Rule
The diluted share count used must be visible to the user.

---

## 11. Scenario Framework

V1 must support three scenarios:
- Bear
- Base
- Bull

For each scenario, the following should be explicit:
- revenue growth path
- operating margin path
- tax rate
- D\&A assumption
- capex assumption
- NWC assumption
- WACC
- terminal growth

### Rule
Scenarios must be stored and computed separately.
The system must not blend them implicitly.

---

## 12. Sensitivity Analysis

## 12.1 Required Sensitivity
V1 should provide at minimum a sensitivity table on:
- WACC
- terminal growth

Example structure:
- rows = WACC values
- columns = terminal growth values
- cells = implied value per share

### Purpose
This helps expose how fragile the valuation is to the two most important long-term assumptions.

---

## 12.2 Optional Additional Sensitivity
If included later:
- operating margin
- revenue growth

These are not mandatory for V1.

---

## 13. Required Outputs

The DCF module should output at least:

1. Historical summary table
2. Forecast table by year
3. FCFF by year
4. Discount factors
5. Present value of forecast cash flows
6. Terminal value
7. Present value of terminal value
8. Enterprise value
9. Net debt
10. Equity value
11. Diluted shares outstanding
12. Value per share
13. Scenario comparison
14. WACC / terminal growth sensitivity table

---

## 14. Required Input Transparency

The DCF interface must make visible:

- historical values used
- which line items were mapped from source data
- forecast assumptions
- scenario assumptions
- WACC
- terminal growth
- share count used
- net debt bridge inputs

### Rule
No hidden hardcoded valuation assumptions are allowed.

---

## 15. Failure Conditions

The DCF must fail clearly when any of the following occurs:
- insufficient historical data
- missing required line items
- unsupported asset type
- invalid WACC
- terminal growth greater than or equal to WACC
- invalid or missing share count
- non-sensical forecast assumptions that break the formulas

Failure messages must be explicit enough for the user to understand what is missing or invalid.

---

## 16. Explicitly Excluded from V1

The following are out of scope for V1:
- automatic thesis generation
- automatic management-quality scoring
- advanced accounting adjustments
- segment-level valuation
- quarterly-model-driven forecasting
- Monte Carlo DCF simulation
- probabilistic scenario weighting
- relative valuation engine as a core output
- AI-generated fair value without explicit assumptions

---

## 17. Implementation Philosophy

The DCF layer in V1 should prioritize:
- transparency
- reproducibility
- conservative assumptions
- explicit user control
- graceful failure

over:
- automation theater
- excessive complexity
- false precision
- hidden logic
- aggressive imputation

---

## 18. V1 Practical Defaults

Recommended defaults for V1 UI:
- forecast horizon: 5 years
- scenarios: bear / base / bull
- sensitivity: WACC vs terminal growth
- terminal growth default range: conservative
- all assumptions editable before final valuation is computed

These defaults are for usability, not for replacing analyst judgment.