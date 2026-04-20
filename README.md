# Finance Portfolio Analysis MVP



Local-first finance analytics MVP for U.S. equities.



## What this project does



This V1 MVP supports:



- portfolio loading from CSV

- watchlist loading from CSV

- daily price and metadata refresh using Yahoo Finance

- benchmark comparison using `SPY` and `QQQ`

- deterministic portfolio analytics

- constrained portfolio optimization

- basic Streamlit UI for portfolio review



This project is intentionally conservative. It prioritizes:

- deterministic outputs

- explicit assumptions

- local-first simplicity

- testable modules

- limited V1 scope



---



## Current V1 Scope



### Included

- U.S. common stocks

- `SPY` and `QQQ` as benchmarks

- SQLite local database

- portfolio CSV ingestion

- watchlist CSV ingestion

- daily price history refresh

- asset metadata refresh

- cumulative return, volatility, drawdown, weights, sector exposure

- benchmark comparison

- optimization:

  - minimum variance

  - maximum Sharpe

- Streamlit multipage UI



### Excluded

- broker integration

- order execution

- options

- crypto

- non-U.S. equities

- intraday data

- multi-user support

- cloud deployment

- factor models

- transaction cost modeling

- DCF UI and advanced valuation workflows



---



## Repository Structure

finance_mvp/

├── AGENTS.md

├── README.md

├── requirements.txt

├── .env

├── .env.example

├── docs/

├── app/

│   ├── analytics/

│   ├── config/

│   ├── optimization/

│   ├── providers/

│   ├── repositories/

│   ├── services/

│   ├── storage/

│   ├── ui/

│   └── valuation/

├── data/

│   ├── raw/

│   ├── processed/

│   └── app.db

├── scripts/

└── tests/

## Environment Setup
Create and activate a virtual environment.
Windows PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Create .env from .env.example.
Example:
FRED_API_KEY=
APP_ENV=local
DB_PATH=data/app.db
DEFAULT_BENCHMARK=SPY
SECONDARY_BENCHMARK=QQQ

## Database Initialization
Initialize the SQLite database:
python -m scripts.init_db

This creates the local database file at:
data/app.db

CSV Input Contract
Portfolio CSV

Required columns:
ticker
shares

Optional columns:
cost_basis_per_share
target_weight
notes
Example:
ticker,shares,cost_basis_per_share,target_weight,notes
AAPL,10,180,0.40,Core position
MSFT,5,400,0.30,High quality
NVDA,3,900,0.30,High growth

Watchlist CSV

Required columns:
ticker

Optional columns:
priority
thesis_note

Example:
ticker,priority,thesis_note
AMZN,1,Large cap platform
GOOGL,2,Watch valuation
META,1,Margin strength

## Core Commands

### Load portfolio
python -m scripts.load_portfolio data/raw/portfolio_sample.csv

### Load watchlist
python -m scripts.load_watchlist data/processed/watchlist_sample.csv

### Refresh prices and metadata

If no tickers are passed, this uses:
active portfolio holdings
active watchlist holdings
SPY
QQQ
python -m scripts.refresh_prices --start-date 2025-01-01

### Portfolio summary
python -m scripts.portfolio_summary

### Optimization CLI
python -m scripts.optimize_portfolio --model min_variance
python -m scripts.optimize_portfolio --model max_sharpe

Examples with custom constraints:
python -m scripts.optimize_portfolio --model min_variance --lookback-days 90 --max-weight-per-asset 0.35 --max-weight-per-sector 0.50 --min-cash-weight 0.10
python -m scripts.optimize_portfolio --model max_sharpe --lookback-days 252 --risk-free-rate 0.02

### Run Streamlit app
streamlit run app/ui/Home.py

Streamlit Pages

The current UI includes:
Home
Portfolio Overview
Benchmark Comparison
Watchlist
Optimization

The UI is advisory only. It does not execute trades or modify stored holdings.

### Optimization Notes
V1 optimization supports:
min_variance
max_sharpe

Constraints supported:
long-only
max weight per asset
max weight per sector
minimum cash allocation

Important interpretation note
The V1 minimum variance model is implemented as:

minimum variance over the maximum feasible risky sleeve allowed by the active constraints

This is not a fully unconstrained global cash-plus-risk minimum variance solution.

## Testing
Run the full test suite:
python -m pytest

The project currently includes tests for:
repositories
CSV loaders
analytics
prices and metadata storage
optimization
optimization explainability
service-layer behavior

## Design Principles
This repository does not optimize for looking sophisticated.

It optimizes for:
correctness
readability
explicit assumptions
deterministic outputs
simple local workflows
future extensibility without current bloat

# Next Planned Area
The next major block after the current MVP is:
DCF backend integration for valuation workflows

That work should remain consistent with:
docs/004_dcf_methodology.md
the existing repository/service architecture
explicit user assumptions

## Notes
AGENTS.md defines coding rules for agent-based implementation.
docs/ contains the authoritative project methodology and scope.
local artifacts such as .venv/, data/app.db, and test temp files should remain ignored by Git.
