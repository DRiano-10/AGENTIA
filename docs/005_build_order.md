# Build Order — Finance Portfolio Analysis MVP (V1)

## 1. Purpose

This document defines the implementation sequence for V1 of the Finance Portfolio Analysis MVP.

Its purpose is to ensure that:
- the project is built in a controlled order,
- infrastructure is introduced only when justified,
- dependencies are respected,
- Codex works against clear boundaries,
- the MVP remains simple, local, and robust.

If implementation pressure conflicts with this order, this order takes precedence unless the architecture documents are formally updated.

---

## 2. Build Philosophy

The project must be built according to the following principles:

1. documentation before implementation
2. deterministic logic before assistant features
3. storage contracts before UI
4. portfolio analytics before optimization
5. optimization before valuation UI polish
6. event monitoring before headline intelligence
7. local simplicity before infrastructure expansion

### Rule
No feature should be implemented just because it is easy to generate with AI.
A feature is valid only if:
- it belongs to V1 scope,
- its inputs are already defined,
- its outputs are already defined,
- its dependencies are already stable.

---

## 3. Phase Overview

V1 must be built in this order:

1. documentation freeze
2. repository skeleton
3. configuration and environment setup
4. database initialization
5. provider interfaces
6. market data ingestion
7. metadata ingestion
8. portfolio and watchlist ingestion
9. repository layer
10. analytics engine
11. benchmark comparison
12. drift logic
13. optimization engine
14. financial statement ingestion
15. DCF engine
16. events and headlines ingestion
17. Streamlit UI
18. quality pass and hardening
19. optional assistant/reporting layer

---

## 4. Phase 0 — Documentation Freeze

### Objective
Freeze the project definition before writing production code.

### Required Deliverables
- `000_product_charter.md`
- `001_scope_v1.md`
- `002_data_contracts.md`
- `003_metric_definitions.md`
- `004_dcf_methodology.md`
- `005_build_order.md`

### Exit Criteria
- all scope decisions are documented
- all canonical data structures are defined
- all core analytics are defined
- DCF methodology is frozen
- build order is explicitly accepted

### Rule
No module implementation should begin before this phase is complete.

---

## 5. Phase 1 — Repository Skeleton

### Objective
Create a clean project structure that matches the architecture and documents.

### Required Deliverables

Recommended structure:

```text
finance_mvp/
│
├── AGENTS.md
├── README.md
├── requirements.txt
├── .env.example
│
├── docs/
│   ├── 000_product_charter.md
│   ├── 001_scope_v1.md
│   ├── 002_data_contracts.md
│   ├── 003_metric_definitions.md
│   ├── 004_dcf_methodology.md
│   └── 005_build_order.md
│
├── app/
│   ├── config/
│   ├── providers/
│   ├── storage/
│   ├── repositories/
│   ├── analytics/
│   ├── optimization/
│   ├── valuation/
│   ├── services/
│   └── ui/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── app.db
│
├── scripts/
│   ├── init_db.py
│   ├── refresh_prices.py
│   ├── refresh_metadata.py
│   ├── refresh_financials.py
│   ├── refresh_events.py
│   ├── load_portfolio.py
│   └── load_watchlist.py
│
└── tests/
    ├── test_providers/
    ├── test_repositories/
    ├── test_analytics/
    ├── test_optimization/
    └── test_valuation/
````

### Exit Criteria

* all directories exist
* naming is consistent
* no ambiguous folders remain
* the repo can be opened and understood immediately

---

## 6. Phase 2 — Configuration and Environment Setup

### Objective

Establish a minimal, repeatable local environment.

### Required Deliverables

* `requirements.txt`
* `.env.example`
* config loader
* provider key placeholders where needed
* path conventions for local data storage

### Required Packages for Initial V1

* `streamlit`
* `pandas`
* `numpy`
* `yfinance`
* `httpx` or `requests`
* `pydantic`
* `cvxpy`
* `pytest`
* `python-dotenv`
* `plotly`

### Exit Criteria

* project installs in a clean virtual environment
* environment variables load correctly
* no credentials are hardcoded
* all scripts can import the project modules without path chaos

---

## 7. Phase 3 — Database Initialization

### Objective

Create the SQLite schema that matches the data contracts.

### Required Deliverables

* `scripts/init_db.py`
* SQL schema creation logic
* indexes and uniqueness constraints matching `002_data_contracts.md`

### Required Tables

* `portfolio_positions`
* `watchlist_items`
* `asset_metadata`
* `prices_daily`
* `financial_statements_annual`
* `financial_statements_quarterly`
* `filings`
* `earnings_events`
* `dividend_events`
* `insider_activity`
* `headlines`
* `macro_series`
* `refresh_log`

### Exit Criteria

* database initializes from scratch
* constraints work
* duplicate prevention is verified
* schema matches the data contracts document exactly

### Rule

The schema must not diverge from the contracts for implementation convenience.

---

## 8. Phase 4 — Provider Interfaces

### Objective

Create uniform provider abstractions before writing ingestion logic.

### Required Deliverables

* abstract or protocol-style provider interfaces
* one file per provider family
* normalized response models where useful

### Providers in V1

* Yahoo Finance provider
* SEC provider
* FRED provider
* basic headlines provider, if implemented through Yahoo or another free source

### Example Responsibilities

* `YahooPriceProvider`
* `YahooMetadataProvider`
* `SECFinancialsProvider`
* `SECFilingsProvider`
* `FREDMacroProvider`

### Exit Criteria

* providers expose clean method signatures
* analytics code does not know provider internals
* providers are swappable at the module boundary

### Rule

Do not let raw JSON payloads leak beyond provider or ingestion code.

---

## 9. Phase 5 — Market Data Ingestion

### Objective

Ingest and store daily price history for supported securities and benchmarks.

### Required Deliverables

* `refresh_prices.py`
* Yahoo price pull logic
* normalization into canonical format
* upsert into `prices_daily`
* refresh logging

### Minimum Supported Names

* all portfolio tickers
* all watchlist tickers
* `SPY`
* `QQQ`

### Exit Criteria

* daily prices can be refreshed repeatedly without duplicating rows
* adjusted close is stored when available
* invalid tickers fail clearly
* refresh logs are written

### Tests

* valid ticker ingestion
* invalid ticker handling
* duplicate prevention
* correct date normalization

---

## 10. Phase 6 — Metadata Ingestion

### Objective

Populate `asset_metadata` for all tracked securities.

### Required Deliverables

* `refresh_metadata.py`
* sector/industry/company name retrieval
* support flagging for V1 eligibility

### Exit Criteria

* all tracked names have metadata rows after refresh
* unsupported assets are clearly flagged
* `SPY` and `QQQ` are handled as `benchmark_etf`

### Tests

* metadata upsert
* asset type classification
* missing field handling

---

## 11. Phase 7 — Portfolio and Watchlist Ingestion

### Objective

Allow the user to load portfolio and watchlist data into the system.

### Required Deliverables

* `load_portfolio.py`
* `load_watchlist.py`
* CSV validation
* clear error messages for invalid files

### Exit Criteria

* portfolio CSV can be loaded
* watchlist CSV can be loaded
* duplicates are rejected according to the contract
* data lands in canonical tables

### Tests

* missing required columns
* duplicate tickers
* invalid numeric values
* uppercase normalization

---

## 12. Phase 8 — Repository Layer

### Objective

Create a clean database access layer between storage and analytics.

### Required Deliverables

Repositories or equivalent modules for:

* portfolio positions
* watchlist items
* prices
* metadata
* financial statements
* events
* macro series
* refresh logs

### Exit Criteria

* the rest of the application never writes raw SQL everywhere
* reads and writes are centralized
* repository outputs align with canonical tables

### Rule

UI and analytics must depend on repositories or service-layer outputs, not on ad hoc SQL calls.

---

## 13. Phase 9 — Analytics Engine

### Objective

Implement the core deterministic portfolio analytics defined in `003_metric_definitions.md`.

### Required Deliverables

Modules for:

* return series generation
* cumulative return
* volatility
* downside volatility
* Sharpe ratio
* Sortino ratio
* drawdown
* correlation matrix
* position weights
* sector exposure
* top position concentration

### Exit Criteria

* metrics reproduce consistently from stored data
* formulas match the methodology document
* missing data handling is explicit

### Tests

* simple deterministic return examples
* drawdown correctness
* annualization correctness
* correlation alignment behavior
* sector aggregation correctness

### Rule

No metric should be implemented unless it already exists in `003_metric_definitions.md`.

---

## 14. Phase 10 — Benchmark Comparison

### Objective

Add portfolio vs benchmark comparison using stored benchmark series.

### Required Deliverables

* benchmark selection logic
* aligned return comparison
* cumulative comparison outputs
* excess return calculation

### Benchmarks Supported in V1

* `SPY`
* `QQQ`

### Exit Criteria

* the user can compare the portfolio against one selected benchmark
* benchmark-relative charts and summary metrics are stable
* missing benchmark data is surfaced clearly

---

## 15. Phase 11 — Drift Logic

### Objective

Implement current-vs-target allocation comparison.

### Required Deliverables

* current weight calculation
* drift per asset
* absolute drift
* optional aggregate drift score

### Exit Criteria

* drift is computed only when target weights exist
* missing targets are not silently treated as zero
* largest drifts are easy to inspect

### Tests

* exact match to target
* overweight case
* underweight case
* missing target weights

---

## 16. Phase 12 — Optimization Engine

### Objective

Implement the two optimization routines required for V1.

### Required Deliverables

* minimum variance optimizer
* maximum Sharpe optimizer
* constraint handling:

  * long-only
  * max weight per asset
  * max weight per sector
  * minimum cash allocation

### Exit Criteria

* both optimizers run on valid portfolio data
* outputs are interpretable as suggested weights
* rebalance gap can be computed against current weights

### Tests

* weights sum correctly
* long-only is respected
* asset cap is respected
* sector cap is respected
* cash floor is respected

### Rule

Do not add advanced portfolio construction models in V1.

---

## 17. Phase 13 — Financial Statement Ingestion

### Objective

Ingest normalized financial statement data needed for valuation.

### Required Deliverables

* `refresh_financials.py`
* annual financial statement pull
* canonical line item mapping
* validation and storage in annual statement table
* optional quarterly ingestion if feasible without destabilizing V1

### Exit Criteria

* at least one supported company can be ingested into canonical annual financial statement format
* required DCF line items are available or explicitly flagged missing
* provider-specific labels are normalized

### Tests

* line item mapping
* period parsing
* canonical storage format
* missing required line item behavior

---

## 18. Phase 14 — DCF Engine

### Objective

Implement the FCFF-based valuation engine according to `004_dcf_methodology.md`.

### Required Deliverables

* historical extraction logic
* forecast logic
* FCFF calculation
* WACC application
* terminal value
* enterprise value bridge
* equity value
* value per share
* base / bull / bear scenarios
* WACC vs terminal growth sensitivity table

### Exit Criteria

* the DCF runs for at least one eligible company
* assumptions are visible and editable
* invalid cases fail clearly
* outputs match the methodology document

### Tests

* FCFF formula correctness
* terminal value constraint (`g < WACC`)
* net debt bridge correctness
* value per share calculation
* scenario separation

### Rule

No hidden assumptions. No auto-generated “fair value” without explicit inputs.

---

## 19. Phase 15 — Events and Headlines Ingestion

### Objective

Add the monitoring layer for filings, earnings-related events, dividends, insider activity, and basic headlines.

### Required Deliverables

* `refresh_events.py`
* provider ingestion logic for each event family as available
* storage into event tables
* refresh logging

### Exit Criteria

* tracked tickers can show recent structured event records
* duplicates are controlled
* missing fields are handled explicitly

### Tests

* event deduplication
* date normalization
* empty provider response handling

### Rule

This layer is for awareness and monitoring, not advanced event intelligence.

---

## 20. Phase 16 — Streamlit UI

### Objective

Create a usable local interface on top of deterministic services.

### Required Views

* portfolio overview
* watchlist view
* analytics view
* benchmark comparison view
* drift / rebalance view
* optimization view
* DCF view
* events / headlines view

### Exit Criteria

* the app runs locally
* the user can use the main workflows without touching internal code
* the UI consumes service-layer or repository outputs only
* errors are shown clearly instead of crashing the app

### Rule

The UI must not contain core financial calculation logic.

---

## 21. Phase 17 — Quality Pass and Hardening

### Objective

Stabilize the MVP before adding any assistant layer.

### Required Deliverables

* cleanup of naming and imports
* error handling improvements
* logging pass
* test coverage improvements
* README usage instructions
* environment setup instructions

### Exit Criteria

* project can be cloned and run locally without chaos
* major workflows are documented
* failure cases are understandable
* duplicated logic is reduced

---

## 22. Phase 18 — Optional Assistant / Reporting Layer

### Objective

Add a thin explanatory layer only after the deterministic system is stable.

### Allowed Functions

* summarize portfolio status
* summarize recent events
* explain optimizer output
* explain DCF scenario differences
* generate simple daily or weekly brief text

### Not Allowed

* replacing deterministic calculations
* inventing missing assumptions
* issuing autonomous buy/sell decisions
* bypassing the canonical analytics layer

### Exit Criteria

* assistant outputs are grounded in stored system outputs
* assistant text never substitutes for the analytical engine

---

## 23. Ticketing Rules for Codex

Every implementation task given to Codex must include:

1. objective
2. files to create or modify
3. dependencies
4. acceptance criteria
5. tests required
6. explicit non-goals if needed

### Example Ticket Structure

**Objective**
Implement portfolio CSV ingestion into `portfolio_positions`.

**Files**

* `scripts/load_portfolio.py`
* `app/repositories/portfolio_repository.py`
* `tests/test_repositories/test_portfolio_load.py`

**Acceptance Criteria**

* validates required columns
* rejects duplicate tickers in upload
* normalizes tickers to uppercase
* stores rows in canonical schema
* raises clear errors on invalid numeric fields

**Tests**

* valid file
* duplicate ticker
* missing shares
* invalid target weight

---

## 24. Freeze Rules During Implementation

The following are frozen for V1 unless explicitly revised in the docs first:

* scope
* canonical data schema
* metric definitions
* DCF methodology
* optimization set
* supported asset universe
* benchmark set

### Rule

If code wants a shortcut that violates a document, the code is wrong, not the document.

---

## 25. Explicit Anti-Patterns

The following are forbidden in V1:

* starting with the UI before storage and analytics exist
* adding FastAPI before the local app works
* adding LangGraph before the deterministic system works
* mixing provider parsing into analytics code
* hiding assumptions in the DCF
* shipping metrics that are not documented
* storing raw unnormalized payloads as application truth
* adding extra asset classes mid-build
* implementing assistant-first workflows before the engine is stable

---

## 26. Definition of MVP Completion

V1 is considered complete only if all of the following are true:

1. portfolio and watchlist can be loaded
2. prices and metadata can be refreshed
3. portfolio analytics work from stored canonical data
4. benchmark comparison works
5. drift logic works
6. both optimization routines work with V1 constraints
7. the DCF works for at least one eligible company
8. event monitoring works at a basic usable level
9. the Streamlit app runs locally and exposes the main workflows
10. the system does not depend on paid APIs
11. the system remains within V1 scope

```


