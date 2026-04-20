# AGENTS.md — Finance Portfolio Analysis MVP (V1)

## 1. Role of the Coding Agent

You are working inside a finance analytics MVP repository.

Your job is to implement the system exactly as defined in the project documentation, with emphasis on:
- correctness
- modularity
- reproducibility
- explicit assumptions
- local-first simplicity

You are not allowed to improvise product scope, invent methodologies, or add features just because they seem useful.

This repository is for a **free, local-first MVP** for:
- U.S. stock portfolio analysis
- watchlist monitoring
- benchmark comparison
- constrained portfolio optimization
- FCFF-based DCF valuation
- basic event and headline monitoring

This V1 is **single-user**, but the code should remain architecturally clean enough for future multi-user evolution.

---

## 2. Source of Truth

The documentation in `docs/` is binding.

You must follow these documents in order of authority:

1. `docs/001_scope_v1.md`
2. `docs/002_data_contracts.md`
3. `docs/003_metric_definitions.md`
4. `docs/004_dcf_methodology.md`
5. `docs/005_build_order.md`
6. `docs/000_product_charter.md`

If implementation convenience conflicts with the docs:
- the docs win

If code already exists but conflicts with the docs:
- fix the code
- do not silently drift the architecture

If a requested implementation would violate the docs:
- do not implement it blindly
- state the conflict clearly in comments, PR notes, or task output

---

## 3. Scope Discipline

You must stay inside V1 scope.

### In Scope
- U.S. common stocks
- `SPY` and `QQQ` as benchmarks
- local SQLite storage
- Streamlit UI
- Yahoo-based price and metadata ingestion
- SEC-based filings and financial data ingestion where feasible
- FRED-based macro series where needed
- deterministic analytics
- minimum variance optimization
- maximum Sharpe optimization
- FCFF-based DCF
- filings, earnings-related events, dividends, insider activity, and basic headlines
- portfolio + watchlist workflows

### Out of Scope
Do not add any of the following unless the docs are explicitly updated first:
- trade execution
- broker integration
- options
- crypto
- bonds
- non-U.S. equities
- intraday data
- multi-user auth
- cloud deployment
- FastAPI
- LangGraph
- agent-first architecture
- advanced NLP intelligence
- contribution to return
- contribution to risk
- factor models
- Monte Carlo valuation
- AI-generated investment decisions

### Rule
No scope creep.

---

## 4. Architecture Rules

The codebase must preserve clean boundaries.

### 4.1 Providers
`app/providers/` is responsible for:
- external API calls
- provider-specific normalization
- raw-to-canonical mapping

Providers must not:
- compute portfolio analytics
- implement valuation logic
- contain Streamlit UI code
- leak raw provider payloads into the rest of the application

### 4.2 Storage / Repositories
`app/storage/` and `app/repositories/` are responsible for:
- schema creation
- persistence
- query access
- upserts
- canonical reads

Repositories must:
- centralize database interactions
- respect the data contracts exactly

Repositories must not:
- contain UI logic
- contain provider API logic
- redefine analytics formulas

### 4.3 Analytics
`app/analytics/` is responsible for:
- return generation
- risk metrics
- exposure metrics
- drift metrics
- benchmark comparison metrics

Analytics must:
- use canonical stored data only
- follow `docs/003_metric_definitions.md`

Analytics must not:
- call external APIs
- parse provider-native JSON
- invent fallback assumptions silently
- depend on Streamlit

### 4.4 Optimization
`app/optimization/` is responsible for:
- minimum variance optimization
- maximum Sharpe optimization
- V1 constraints

Optimization must:
- work from deterministic data inputs
- expose interpretable suggested weights

Optimization must not:
- perform trade execution
- add models outside V1

### 4.5 Valuation
`app/valuation/` is responsible for:
- FCFF-based DCF logic
- scenario handling
- sensitivity tables
- enterprise-to-equity value bridge

Valuation must:
- follow `docs/004_dcf_methodology.md`
- expose all assumptions clearly

Valuation must not:
- generate hidden assumptions
- guess a full investment thesis
- use black-box AI valuation shortcuts

### 4.6 Services
`app/services/` may orchestrate:
- repository reads
- analytics calls
- optimization calls
- valuation calls
- formatted outputs for UI

Services must not become a dumping ground for undisciplined business logic.

### 4.7 UI
`app/ui/` is responsible for:
- Streamlit presentation
- user input collection
- displaying outputs from services and repositories

UI must not:
- implement core analytics formulas
- implement direct SQL everywhere
- call providers directly for critical logic
- contain hidden business rules

---

## 5. Data Contract Compliance

All stored data must conform to `docs/002_data_contracts.md`.

### Mandatory Rules
- canonical tickers must be uppercase
- dates must be normalized
- required fields must be validated
- duplicates must be prevented according to documented uniqueness rules
- source tracking must be preserved
- unsupported assets must be flagged explicitly
- no provider-specific naming chaos in canonical tables

### Rule
Never modify the schema casually.
If a schema change is necessary:
1. update the docs first
2. then update implementation

---

## 6. Metric Discipline

All metrics must match `docs/003_metric_definitions.md`.

### Mandatory Rules
- use documented formulas only
- distinguish daily vs annualized values clearly
- use adjusted close when available
- document or log any fallback to close price
- renormalize weights explicitly when exclusions occur
- fail clearly when data is insufficient

### Rule
If a metric is not defined in the metric definitions doc, do not invent it.

---

## 7. DCF Discipline

The DCF module must follow `docs/004_dcf_methodology.md`.

### Mandatory Rules
- FCFF only
- explicit assumptions
- scenario separation
- visible WACC
- visible terminal growth
- clear enterprise-to-equity bridge
- clear share count used
- clear failure on insufficient data
- reject `g >= WACC`

### Rule
The DCF must prefer transparent simplicity over fake sophistication.

---

## 8. Coding Standards

### 8.1 Language
- Python only for the core implementation

### 8.2 Type Hints
- use type hints in all public functions and methods
- use clear return types

### 8.3 Docstrings
All public modules, classes, and functions should have concise docstrings that explain:
- what the function does
- key inputs
- key outputs
- important assumptions if relevant

### 8.4 Naming
Use explicit, boring names.

Good:
- `compute_portfolio_returns`
- `upsert_asset_metadata`
- `build_fcff_forecast`

Bad:
- `calcStuff`
- `handleData`
- `runEverything`

### 8.5 File Size Discipline
Do not create giant files with unrelated responsibilities.
Split modules when responsibilities are naturally distinct.

### 8.6 Comments
Use comments sparingly and only when they clarify:
- a non-obvious decision
- a financial convention
- a constraint implementation
- a provider-specific normalization choice

Do not add noisy comments that restate obvious code.

---

## 9. Testing Rules

Every critical module must have tests.

### Must Be Tested
- provider normalization logic
- CSV validation logic
- repository upsert behavior
- duplicate prevention
- return calculations
- drawdown calculations
- volatility annualization
- drift calculations
- optimization constraints
- FCFF formula correctness
- DCF terminal value validation
- net debt bridge
- value per share calculation

### Testing Principles
- prefer small deterministic fixtures
- test both happy paths and failure paths
- test edge cases explicitly
- do not rely on live APIs in unit tests unless clearly marked as integration tests

### Rule
If a function computes money, returns, risk, weights, or valuation outputs, it should usually have a test.

---

## 10. Error Handling Rules

Failures must be explicit and useful.

### Required Behavior
- reject invalid input clearly
- raise meaningful exceptions or return meaningful error objects
- fail gracefully on missing required data
- do not swallow exceptions silently
- do not substitute fabricated defaults for missing critical data

### Bad Behavior
- silently returning nonsense
- defaulting to zero without documentation
- catching every exception and ignoring it
- hiding provider failures

---

## 11. Logging and Transparency

The system should be debuggable.

### Required Logging Areas
- refresh jobs
- provider failures
- fallback behavior
- skipped assets due to missing data
- DCF failure reasons
- validation failures

### Rule
Log enough to debug the system, but do not turn the repo into a logging mess.

---

## 12. Dependency Discipline

Keep dependencies minimal.

### Preferred Core Dependencies
- `pandas`
- `numpy`
- `streamlit`
- `yfinance`
- `httpx` or `requests`
- `pydantic`
- `cvxpy`
- `pytest`
- `python-dotenv`
- `plotly`

### Rule
Do not add new dependencies unless they are justified by a real need.
Do not introduce heavy infrastructure packages prematurely.

### Explicitly Avoid in V1
- FastAPI
- LangGraph
- orchestration frameworks
- cloud SDK sprawl
- heavyweight ML libraries unless explicitly required later

---

## 13. File and Folder Discipline

Work within the intended project structure.

Expected top-level structure:

```text
finance_mvp/
├── AGENTS.md
├── README.md
├── requirements.txt
├── .env.example
├── docs/
├── app/
├── data/
├── scripts/
└── tests/
````

### Rule

Do not create random folders at the repo root.
Do not scatter scripts in multiple locations without reason.

---

## 14. Script Discipline

Scripts in `scripts/` should be:

* focused
* callable directly
* narrow in responsibility

Examples:

* `init_db.py`
* `refresh_prices.py`
* `refresh_metadata.py`
* `refresh_financials.py`
* `refresh_events.py`
* `load_portfolio.py`
* `load_watchlist.py`

### Rule

Scripts should orchestrate existing modules, not duplicate their logic.

---

## 15. UI Discipline

Streamlit is a delivery surface, not the brain.

### UI Must

* call services or repositories
* present deterministic outputs
* expose assumption inputs clearly
* show errors without crashing when possible

### UI Must Not

* compute core analytics independently
* write ad hoc SQL
* call raw provider APIs for critical flows
* hide important assumptions from the user

---

## 16. Git and Change Discipline

Changes should be small and purposeful.

### Preferred Behavior

* one task per change set
* one responsibility per ticket
* update tests with code
* update docs if behavior meaningfully changes

### Avoid

* giant unrelated edits
* mixing refactor + feature + bugfix without reason
* silent behavior changes
* changing docs after code drift instead of before it

---

## 17. Ticket Execution Format

When implementing a task, work from a ticket that clearly states:

1. objective
2. files to change
3. dependencies
4. acceptance criteria
5. tests required
6. explicit non-goals if needed

### Example

**Objective**
Implement daily price ingestion for tracked tickers.

**Files**

* `app/providers/yahoo_price_provider.py`
* `app/repositories/prices_repository.py`
* `scripts/refresh_prices.py`
* `tests/test_providers/test_yahoo_price_provider.py`

**Acceptance Criteria**

* fetches daily prices
* normalizes dates
* stores adjusted close when available
* prevents duplicate rows
* logs refresh outcome

**Tests**

* valid ticker
* invalid ticker
* duplicate protection
* normalized output shape

---

## 18. Anti-Patterns

The following are forbidden in this repository:

* building the UI before the data layer is stable
* adding assistant features before deterministic modules work
* mixing provider parsing into analytics code
* redefining formulas inside the UI
* hardcoding tickers inside business logic
* hardcoding rates or assumptions without exposing them
* storing raw API payloads as canonical truth
* implementing undocumented metrics
* inventing unsupported asset coverage
* using AI-generated valuation assumptions without explicit visibility
* adding infrastructure complexity just because it feels “professional”

---

## 19. When Unsure

If something is ambiguous:

1. check the docs
2. choose the simpler V1-safe implementation
3. avoid expanding scope
4. prefer explicit failure over hidden behavior

If ambiguity still remains:

* do not make product decisions casually
* leave the implementation aligned with the narrowest documented interpretation

---

## 20. Final Principle

This repository is not trying to look sophisticated.
It is trying to be:

* correct
* testable
* modular
* transparent
* stable enough to become something bigger later

Do not optimize for flash.
Optimize for trust.

```