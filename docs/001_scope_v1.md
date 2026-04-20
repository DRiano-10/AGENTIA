# Product Charter — Finance Portfolio Analysis MVP (V1)

## 1. Product Name
Finance Portfolio Analysis MVP

## 2. Purpose
Build a free, local-first MVP that automates the most important basic workflows for U.S. equity portfolio analysis. The system must help the user centralize portfolio monitoring, watchlist tracking, basic valuation, structured event monitoring, and constrained portfolio optimization without relying on paid data vendors.

This V1 is intended for a single user, but the architecture must be designed so that a future version can support multiple users in an investment committee or fund board environment.

## 3. Problem Statement
Current portfolio analysis workflows are fragmented, manual, and inconsistent. Data collection, monitoring, basic optimization, and valuation often require switching between multiple tools, spreadsheets, websites, and ad hoc processes.

The MVP aims to replace that fragmented workflow with one centralized system that:
- ingests free financial data,
- stores it in a consistent local structure,
- computes repeatable portfolio metrics,
- supports watchlist analysis,
- provides a traceable FCFF-based DCF workflow,
- surfaces key structured events such as filings, earnings, dividends, insider activity, and basic headlines.

## 4. Primary User
Single user in V1.

## 5. Future User
Small group of decision-makers in a fund or investment committee setting.

## 6. Core Objective of V1
Deliver a working local MVP that allows the user to:
- load and monitor a portfolio,
- maintain a watchlist,
- refresh free market and company data,
- evaluate performance and risk at a basic but reliable level,
- run simple constrained portfolio optimization,
- build a traceable FCFF DCF for eligible U.S. companies,
- monitor key structured corporate events and a basic headlines feed.

## 7. Target Asset Universe
- U.S. listed common stocks only.

Excluded from V1 universe:
- ETFs as analyzable portfolio assets,
- crypto,
- options,
- bonds,
- non-U.S. equities.

Note: SPY and QQQ are allowed as reference benchmarks even though the asset universe of the portfolio engine is limited to U.S. stocks.

## 8. Base Currency
USD

## 9. Data Frequency
Primary operating frequency:
- Daily

Secondary reporting cadence:
- Weekly summaries may be generated using stored daily data.

V1 does not require intraday functionality.

## 10. Data Sources (Free Only)
The MVP must use free-access data sources only.

Planned providers:
- Yahoo Finance via `yfinance` for daily prices and basic metadata
- SEC EDGAR APIs for filings and company-reported financial data where available
- FRED API for selected macro series and risk-free reference inputs if needed

The system must be designed so that data providers can be swapped later without rewriting the analytics layer.

## 11. Success Criteria
V1 is considered successful if the user can do all of the following in a single local system:

1. Load a portfolio and a watchlist
2. Refresh and store daily market data
3. Review historical performance and basic risk metrics
4. Compare against SPY and/or QQQ
5. Review sector and position concentration
6. Detect drift from target allocations
7. Run at least two constrained optimization routines
8. Run a traceable FCFF DCF on eligible U.S. companies
9. Review filings, earnings-related events, dividends, insider activity, and basic headlines
10. Use the system without relying on paid APIs or manual spreadsheet stitching

## 12. Non-Goals
The following are explicitly out of scope for V1:
- trade execution
- broker integration
- intraday trading workflows
- multi-user authentication
- cloud deployment
- real-time streaming
- options analytics
- global equity coverage
- full institutional portfolio accounting
- automated investment decisions
- advanced factor models
- agent-first workflows
- contribution-to-return and contribution-to-risk analytics
- production-grade committee collaboration features

## 13. Product Principles
1. Deterministic analytics first, assistant layer later
2. Local-first simplicity over unnecessary infrastructure
3. Free data only in V1
4. Traceability over black-box outputs
5. Centralized workflow over fragmented tools
6. Modular architecture so future migration to paid data and multi-user workflows is feasible
7. No financial metric should depend on UI logic
8. No valuation output should hide its assumptions

## 14. Operating Environment
- OS: Windows
- IDE: VS Code
- Main AI coding workflow: Codex
- Version control: GitHub

## 15. Delivery Strategy
This project will be built in layers:
1. scope and documentation
2. data provider interfaces and storage
3. portfolio analytics
4. optimization
5. valuation
6. event monitoring
7. UI
8. optional assistant/reporting layer

## 16. Risks
Main risks in V1:
- fragility of free data sources
- low consistency in free fundamentals across companies
- scope creep from adding too many analytics too early
- overengineering infrastructure before core logic is stable
- poor DCF quality if methodology is not frozen in advance

## 17. Failure Conditions
V1 should be considered unsuccessful if:
- core metrics are not reproducible,
- data refresh breaks easily,
- DCF assumptions are hidden or inconsistent,
- the workflow still depends heavily on spreadsheets and manual stitching,
- the system becomes too complex to run locally,
- the product attempts too many features and delivers none well.

## 18. High-Level Vision Beyond V1
A future version should evolve into a board-ready portfolio intelligence platform that supports:
- multiple users,
- committee workflows,
- richer portfolio construction analytics,
- stronger event intelligence,
- better reporting,
- more robust data vendors,
- structured collaboration around investment decisions.