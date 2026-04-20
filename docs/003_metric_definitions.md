# Metric Definitions — Finance Portfolio Analysis MVP (V1)

## 1. Purpose

This document defines the canonical formulas, conventions, and interpretation rules for the core portfolio analytics in V1.

Its purpose is to ensure that:
- all metrics shown in the application are computed consistently,
- the analytics layer has one authoritative definition for each number,
- the UI does not invent alternative metric logic,
- future extensions remain compatible with the original analytical framework.

If implementation conflicts with this document, this document takes precedence.

---

## 2. General Analytical Conventions

### 2.1 Base Currency
All analytics in V1 are computed in:
- USD

### 2.2 Asset Universe
The analytical engine in V1 supports:
- U.S. common stocks as portfolio assets
- `SPY` and `QQQ` as benchmark instruments

### 2.3 Return Frequency
Core return frequency in V1:
- daily

Weekly views, if shown, must be derived from stored daily data.

### 2.4 Price Field for Returns
Preferred field for return calculation:
- `adjusted_close_price`

Fallback:
- `close_price` only if `adjusted_close_price` is unavailable

This fallback must be explicit and not silent.

### 2.5 Missing Data Convention
If a metric requires a valid aligned return series and one or more required inputs are missing:
- the metric must fail clearly, or
- the unsupported asset must be excluded explicitly from that computation

The application must not silently fabricate missing values.

### 2.6 Weight Convention
Portfolio weights in V1 are expressed as decimals from 0 to 1.

Example:
- 25% = `0.25`

### 2.7 Annualization Convention
Unless otherwise specified:
- trading days per year = `252`

This convention applies to:
- annualized return approximations where needed
- annualized volatility
- Sharpe ratio
- Sortino ratio

---

## 3. Core Inputs Used by the Analytics Layer

The following inputs are considered canonical for metric computation:

- portfolio holdings from `portfolio_positions`
- benchmark history from `prices_daily`
- security metadata from `asset_metadata`
- aligned price history for all valid assets
- optional target weights from `portfolio_positions`

The analytics layer must not call providers directly.

---

## 4. Price-Based Return Definitions

## 4.1 Daily Asset Return

For asset `i` on day `t`, daily simple return is:

\[
r_{i,t} = \frac{P_{i,t}}{P_{i,t-1}} - 1
\]

Where:
- \(P_{i,t}\) = preferred adjusted close price for asset `i` on day `t`
- \(P_{i,t-1}\) = previous valid trading day adjusted close price

### Rules
- the first observation in a series has no return
- if the denominator is missing or invalid, the return for that date is undefined
- no forward-filling of prices for return generation in V1

---

## 4.2 Portfolio Daily Return

For portfolio weights \(w_i\) and asset returns \(r_{i,t}\):

\[
r_{p,t} = \sum_{i=1}^{N} w_i \, r_{i,t}
\]

Where:
- \(N\) = number of valid portfolio assets included in the calculation
- \(w_i\) = portfolio weight of asset `i`
- \(r_{i,t}\) = daily return of asset `i`

### Rules
- weights should be based on current portfolio composition for V1 unless otherwise specified
- if an asset lacks sufficient data in the selected window, it may be excluded, but the exclusion must be explicit
- weights used in the actual calculation must be renormalized across valid included assets if exclusions occur

---

## 4.3 Benchmark Daily Return

For selected benchmark `b`:

\[
r_{b,t} = \frac{P_{b,t}}{P_{b,t-1}} - 1
\]

Where:
- \(P_{b,t}\) = adjusted close benchmark price on day `t`

Same missing-data rules apply as for asset returns.

---

## 5. Cumulative Performance Metrics

## 5.1 Cumulative Return

For a return series from time 1 to T:

\[
R_{\text{cum}} = \prod_{t=1}^{T}(1 + r_t) - 1
\]

This applies to:
- individual assets
- the portfolio
- the benchmark

### Interpretation
Cumulative return measures total compounded growth over the selected time window.

---

## 5.2 Portfolio Value Index

To visualize performance, the system may create a normalized value index:

\[
V_t = V_0 \prod_{k=1}^{t}(1 + r_k)
\]

Default base value:
- \(V_0 = 100\)

### Interpretation
This is a charting convenience metric, not an accounting NAV.

---

## 6. Risk Metrics

## 6.1 Daily Volatility

For return series \(r_t\) with sample standard deviation \(s_r\):

\[
\sigma_{\text{daily}} = s_r
\]

### Rule
Use sample standard deviation, not population standard deviation.

---

## 6.2 Annualized Volatility

\[
\sigma_{\text{ann}} = \sigma_{\text{daily}} \sqrt{252}
\]

### Interpretation
Annualized volatility measures dispersion of returns scaled to a standard trading year.

---

## 6.3 Downside Volatility

Let the minimum acceptable return in V1 be:

\[
MAR = 0
\]

Then downside deviation is computed using only negative return observations:

\[
\sigma_{\text{down}} = \sqrt{ \frac{1}{n} \sum_{t=1}^{n} \min(r_t - MAR, 0)^2 }
\]

Annualized downside volatility:

\[
\sigma_{\text{down,ann}} = \sigma_{\text{down}} \sqrt{252}
\]

### Interpretation
This measures harmful volatility only.

---

## 6.4 Maximum Drawdown

Let cumulative wealth index be \(V_t\), and running peak be:

\[
Peak_t = \max(V_1, V_2, \dots, V_t)
\]

Drawdown at time \(t\):

\[
DD_t = \frac{V_t}{Peak_t} - 1
\]

Maximum drawdown:

\[
MDD = \min_t(DD_t)
\]

### Interpretation
Maximum drawdown is the worst peak-to-trough decline over the selected window.

### Rule
It should be reported as a negative percentage or clearly labeled magnitude.

---

## 7. Risk-Adjusted Performance Metrics

## 7.1 Sharpe Ratio

Let:
- \(r_t\) = portfolio return
- \(r_{f,t}\) = risk-free return per day

Excess daily return:

\[
r^{ex}_t = r_t - r_{f,t}
\]

Sharpe ratio:

\[
Sharpe = \frac{\overline{r^{ex}}}{\sigma_{r}} \sqrt{252}
\]

Where:
- \(\overline{r^{ex}}\) = mean daily excess return
- \(\sigma_r\) = standard deviation of daily portfolio returns

### V1 Convention
If daily risk-free data is not yet wired:
- default risk-free rate may temporarily be set to 0 only if explicitly documented in the app

### Interpretation
Sharpe measures excess return earned per unit of total volatility.

---

## 7.2 Sortino Ratio

\[
Sortino = \frac{\overline{r^{ex}}}{\sigma_{\text{down}}} \sqrt{252}
\]

Where:
- \(\overline{r^{ex}}\) = mean daily excess return
- \(\sigma_{\text{down}}\) = downside deviation

### Interpretation
Sortino measures excess return per unit of downside risk only.

---

## 8. Benchmark Comparison Metrics

## 8.1 Excess Return vs Benchmark

\[
ExcessReturn = R_{p,\text{cum}} - R_{b,\text{cum}}
\]

Where:
- \(R_{p,\text{cum}}\) = cumulative portfolio return
- \(R_{b,\text{cum}}\) = cumulative benchmark return

### Interpretation
Positive value means the portfolio outperformed the selected benchmark over the selected period.

---

## 8.2 Tracking Difference (Simple V1 Version)

For a given window:

\[
TrackingDifference = R_{p,\text{cum}} - R_{b,\text{cum}}
\]

### Note
V1 does not require tracking error unless explicitly added later.

---

## 8.3 Relative Performance Index

The UI may display both portfolio and benchmark normalized to the same starting value, for example 100.

This is a charting construct derived from cumulative return logic and not a separate metric.

---

## 9. Concentration and Exposure Metrics

## 9.1 Position Weight

For asset `i`:

\[
w_i = \frac{MV_i}{\sum_{j=1}^{N} MV_j}
\]

Where:
- \(MV_i\) = market value of asset `i`
- total denominator includes only supported included portfolio assets

If market value is not yet computed dynamically, the system may use:
- user-provided position sizes and latest close price

### Interpretation
This is the share of total invested portfolio value allocated to a specific asset.

---

## 9.2 Sector Exposure

For sector `s`:

\[
W_s = \sum_{i \in s} w_i
\]

Where:
- \(i \in s\) means asset `i` belongs to sector `s`

### Rules
- sector comes from `asset_metadata.sector`, unless valid override logic is explicitly applied
- missing sectors must be surfaced as `Unknown` or similar explicit bucket

---

## 9.3 Top Position Concentration

The system may report:
- top 1 weight
- top 3 combined weight
- top 5 combined weight

Definitions:

\[
TopK = \sum_{i \in K} w_i
\]

Where:
- \(K\) = set of the K largest weights

### Interpretation
This measures how concentrated the portfolio is in its largest names.

---

## 9.4 Herfindahl-Hirschman Concentration Index (Optional V1 Metric)

If included:

\[
HHI = \sum_{i=1}^{N} w_i^2
\]

### Interpretation
Higher values imply greater concentration.

### Note
This metric is optional in V1 and must be clearly labeled if implemented.

---

## 10. Correlation Metrics

## 10.1 Pairwise Correlation Matrix

For two return series \(r_i\) and \(r_j\):

\[
\rho_{ij} = \frac{\operatorname{Cov}(r_i, r_j)}{\sigma_i \sigma_j}
\]

### Rules
- compute using aligned daily returns
- only valid overlapping observations should be used
- if overlap is insufficient, correlation must be omitted or flagged

### Interpretation
Correlation measures co-movement, not causality.

---

## 11. Drift Metrics

## 11.1 Weight Drift

For asset `i`:

\[
Drift_i = w^{current}_i - w^{target}_i
\]

Where:
- \(w^{current}_i\) = actual current portfolio weight
- \(w^{target}_i\) = target portfolio weight

### Interpretation
Positive drift means the asset is overweight relative to target.
Negative drift means it is underweight relative to target.

### Rule
Drift can only be computed when target weights are defined.

---

## 11.2 Absolute Drift

\[
AbsDrift_i = |w^{current}_i - w^{target}_i|
\]

### Use
This is useful for:
- ranking deviations
- triggering rebalance alerts

---

## 11.3 Total Portfolio Drift Score (Optional V1 Aggregate)

If implemented:

\[
TotalDrift = \sum_{i=1}^{N} |w^{current}_i - w^{target}_i|
\]

### Interpretation
This gives a simple aggregate measure of how far the current portfolio has moved away from target.

---

## 12. Optimization Output Metrics

V1 includes optimization routines but this document only defines the outputs that should be interpretable.

## 12.1 Suggested Weight

For each asset `i`, the optimizer may produce:

\[
w^{opt}_i
\]

Subject to V1 constraints such as:
- long-only
- max weight per asset
- max weight per sector
- minimum cash allocation

---

## 12.2 Rebalance Gap

\[
RebalanceGap_i = w^{opt}_i - w^{current}_i
\]

### Interpretation
Positive value suggests buying more.
Negative value suggests reducing the position.

### Rule
This is a recommendation signal only in V1, not an execution instruction.

---

## 13. Minimum Data Requirements by Metric

## 13.1 Portfolio Return Metrics
Require:
- at least two valid dates of price data per included asset
- aligned return window
- valid holdings

## 13.2 Volatility and Correlation
Require:
- enough daily observations to compute a stable sample standard deviation/correlation

### V1 Operational Minimum
Recommended minimum:
- 20 daily return observations

If fewer observations exist:
- surface a warning or disable the metric

## 13.3 Drawdown
Require:
- cumulative wealth series over selected window

## 13.4 Drift
Require:
- defined target weights

## 13.5 Benchmark Comparison
Require:
- aligned benchmark and portfolio return histories over the chosen window

---

## 14. Explicitly Excluded Metrics in V1

The following are out of scope for V1:
- contribution to return
- contribution to risk
- tracking error
- information ratio
- beta
- alpha
- factor exposure model
- value at risk
- expected shortfall
- Monte Carlo scenario outputs

If any of these are implemented later, they must be added to this document first.

---

## 15. UI Interpretation Rules

The UI may display computed metrics, but must not redefine them.

Rules:
- labels must match the metric definitions in this document
- annualized vs daily values must be clearly distinguished
- benchmark-relative metrics must name the benchmark used
- if a metric is unavailable due to missing data, the reason must be stated clearly

---

## 16. Quality Control Rules

### 16.1 Reproducibility
Given the same:
- holdings
- benchmark selection
- data window
- stored prices

the system must produce the same metric outputs.

### 16.2 No Silent Fallbacks
If the system falls back from adjusted close to close price, that should be documented or at least logged.

### 16.3 No UI-Side Analytics
The UI must not compute these metrics independently from the analytics layer.

### 16.4 Renormalization Disclosure
If assets are excluded from a metric due to missing data and remaining weights are renormalized, this should be explicit.

---

## 17. V1 Interpretation Philosophy

The analytical layer in V1 should prioritize:
- clarity
- deterministic outputs
- explicit assumptions
- graceful handling of missing data

over:
- false precision
- excessive breadth
- hidden methodological choices
- unstable advanced metrics