# Optimization Methodology — Finance Portfolio Analysis MVP (V1)

## 1. Purpose

This document defines the portfolio optimization methodology for V1.

Its purpose is to ensure that:
- the optimizer is mathematically explicit,
- constraints are transparent,
- optimization remains within MVP scope,
- outputs are interpretable,
- implementation can be delegated without ambiguity.

If implementation conflicts with this document, this document takes precedence.

---

## 2. Scope

V1 optimization supports:
- minimum variance optimization
- maximum Sharpe optimization

V1 optimization does not support:
- asset selection from watchlist
- transaction cost modeling
- turnover constraints
- tax-aware optimization
- short selling
- leverage
- Black-Litterman
- factor optimization

---

## 3. Optimization Universe

The eligible optimization universe in V1 is:
- active portfolio holdings only

Excluded from the optimization universe:
- watchlist-only names
- unsupported assets
- assets with insufficient return history

### Rule
V1 optimizes allocation over current holdings, not security selection.

---

## 4. Inputs

The optimizer requires:
- active portfolio positions
- aligned daily return series
- sector metadata
- current portfolio weights
- user-defined constraint parameters

Optional input:
- risk-free rate for maximum Sharpe

---

## 5. Return and Risk Estimation

### 5.1 Return Data
Use aligned daily simple returns from the canonical analytics layer.

### 5.2 Expected Return Estimate
For V1, expected return should be estimated using historical mean daily returns annualized:

\[
\mu_i = \bar{r_i} \times 252
\]

Where:
- \(\bar{r_i}\) = average daily return of asset \(i\)

### 5.3 Covariance Matrix
Use the sample covariance matrix of aligned daily returns annualized:

\[
\Sigma = Cov(R) \times 252
\]

Where:
- \(R\) = matrix of aligned daily asset returns

### Rule
No advanced expected return model is allowed in V1.

---

## 6. Decision Variables

Let:

\[
w_i
\]

be the weight assigned to asset \(i\).

Let:

\[
w_{cash}
\]

be the cash allocation.

---

## 7. Core Constraints

The optimizer must enforce:

### 7.1 Fully Allocated with Cash
\[
\sum_{i=1}^{N} w_i + w_{cash} = 1
\]

### 7.2 Long-Only
\[
w_i \geq 0
\]

### 7.3 Minimum Cash Allocation
\[
w_{cash} \geq w_{cash}^{min}
\]

### 7.4 Maximum Weight per Asset
\[
w_i \leq w_i^{max}
\]

### 7.5 Maximum Weight per Sector
For each sector \(s\):

\[
\sum_{i \in s} w_i \leq W_s^{max}
\]

---

## 8. Minimum Variance Formulation

V1 minimum variance is implemented in two steps.

### Step 1: Feasible Risky Sleeve
The optimizer first determines the maximum feasible risky allocation allowed by:
- minimum cash constraint
- maximum weight per asset
- maximum weight per sector

This defines the risky sleeve that can be allocated across portfolio holdings while remaining inside V1 constraints.

### Step 2: Minimum Variance Within the Risky Sleeve
Then the optimizer solves:

\[
\min_w \quad w^T \Sigma w
\]

subject to:
- long-only
- asset max weight
- sector max weight
- total risky allocation fixed to the feasible risky sleeve from Step 1

### Interpretation
This means V1 minimum variance should be interpreted as:

**“minimum variance allocation over the maximum feasible risky allocation allowed by the active constraints.”**

It should **not** be interpreted as a fully unconstrained cash-plus-risk global minimum variance solution.

### Why this rule exists
If cash is allowed and no minimum risky allocation is imposed, a naïve minimum variance formulation can collapse into a trivial all-cash or near-all-cash solution. V1 avoids that behavior by fixing the risky sleeve first and then minimizing variance inside it.

## 9. Maximum Sharpe Formulation

For V1, maximize the ex-ante Sharpe ratio:

\[
\max_w \quad \frac{w^T \mu - r_f}{\sqrt{w^T \Sigma w}}
\]

subject to the V1 constraints.

Where:
- \(\mu\) = vector of expected annual returns
- \(r_f\) = annual risk-free rate
- \(\Sigma\) = annualized covariance matrix

### Implementation Note
The implementation may solve an equivalent convex approximation or normalized form if needed by the optimization library, as long as the economic objective remains maximum Sharpe under the stated constraints.

---

## 10. Minimum Data Requirements

Optimization should run only when:
- all included assets have sufficient aligned return history
- sector metadata exists or missing sectors are explicitly bucketed
- the return sample is large enough to produce a covariance matrix

Recommended V1 settings:
- hard minimum required to run optimization: 60 daily return observations
- preferred default lookback window: 252 daily return observations

If fewer than 60 observations are available:
- optimization must fail clearly

If between 60 and 251 observations are available:
- optimization may run, but the UI should display a warning that estimates may be unstable

---

## 11. Outputs

The optimizer must return at least:

- ticker
- current weight
- optimal weight
- rebalance gap
- sector
- model used
- expected portfolio return
- expected portfolio volatility
- expected Sharpe ratio
- cash weight

Where:

\[
RebalanceGap_i = w_i^{opt} - w_i^{current}
\]

### Rule
These outputs are advisory only.
They do not represent executable orders.

---

## 12. Default V1 Parameters

Recommended defaults:
- minimum cash allocation: 0%
- maximum weight per asset: 40%
- maximum weight per sector: 60%
- risk-free rate: 0% unless explicitly supplied
- minimum lookback window: 60 trading days

These defaults must be editable in the UI.

---

## 13. Explicitly Excluded from V1

Do not include:
- buy-list generation from watchlist
- transaction cost penalties
- turnover penalties
- benchmark-relative optimization
- cardinality constraints
- stochastic optimization
- multi-period optimization

---

## 14. Interpretation Philosophy

The V1 optimizer should prioritize:
- transparency
- simple constraints
- reproducibility
- clear outputs

over:
- sophistication theater
- fragile assumptions
- hidden math
- pseudo-institutional complexity