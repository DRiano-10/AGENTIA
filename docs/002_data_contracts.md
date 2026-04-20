Sí, tienes razón. Fue error de formato mío. **No debía ir en `bash`, sino en un solo bloque `md`** de principio a fin.

Copia **todo este bloque completo** dentro de `docs/002_data_contracts.md`:

````md
# Data Contracts — Finance Portfolio Analysis MVP (V1)

## 1. Purpose
This document defines the canonical data structures for V1 of the Finance Portfolio Analysis MVP.

Its purpose is to ensure that:
- providers write data in a consistent way,
- analytics consume only normalized data,
- valuation works on reproducible stored inputs,
- the UI does not invent or reinterpret core data structures,
- future provider swaps do not force a redesign of the analytics layer.

This document is binding for V1. If code conflicts with these contracts, the contracts win.

---

## 2. General Conventions

### 2.1 Database Engine
Primary local database for V1:
- SQLite

### 2.2 Time Zone Convention
All stored dates in V1 must be normalized as:
- `YYYY-MM-DD` for date-only fields
- `YYYY-MM-DD HH:MM:SS` for timestamp fields when needed

Default operating convention:
- U.S. market context
- no timezone-aware datetime handling in V1 unless strictly required by a provider response

If a provider returns timezone-aware timestamps, the ingestion layer must normalize them before persistence.

### 2.3 Currency Convention
Base currency of the system:
- USD

Rules:
- all analytics in V1 must operate in USD
- non-USD assets are out of scope
- if a provider returns a different currency for a supported asset, ingestion must flag it clearly

### 2.4 Ticker Convention
Canonical ticker identifier for V1:
- uppercase string, trimmed
- example: `AAPL`, `MSFT`, `NVDA`

Rules:
- canonical ticker must be stored in uppercase
- leading/trailing spaces must be removed
- provider-specific aliases must not leak into analytics
- the analytics layer must use only canonical tickers

### 2.5 Null Handling
Rules:
- required fields must not be null
- optional fields may be null only if the provider genuinely does not provide the value
- missing critical fields must fail ingestion for that row when the row would become analytically unsafe

### 2.6 Source Tracking
Every stored object coming from an external provider should carry:
- `source`
- `last_updated_at`

This is mandatory for traceability.

### 2.7 Benchmarks
Benchmarks allowed by default in V1:
- `SPY`
- `QQQ`

These may be stored and analyzed as benchmark instruments even though the supported portfolio universe is U.S. common stocks only.

---

## 3. High-Level Data Domains

V1 data is divided into these domains:

1. Portfolio domain
2. Watchlist domain
3. Market price domain
4. Asset metadata domain
5. Fundamentals and financial statements domain
6. Events domain
7. Macro domain
8. System and refresh metadata domain

---

## 4. Canonical Tables

## 4.1 `portfolio_positions`

### Purpose
Stores the user's current portfolio holdings.

### Grain
One row per active portfolio position per ticker.

### Primary Key
- `position_id`

### Uniqueness
- unique on `ticker`

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| position_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker, uppercase |
| shares | REAL | Yes | Number of shares currently held |
| cost_basis_per_share | REAL | No | Average acquisition price per share in USD |
| target_weight | REAL | No | Optional target allocation as decimal from 0 to 1 |
| current_weight_override | REAL | No | Optional manual override; rarely used in V1 |
| sector_override | TEXT | No | Optional manual override if provider metadata is missing |
| notes | TEXT | No | Free text notes |
| is_active | INTEGER | Yes | 1 = active, 0 = inactive |
| created_at | TEXT | Yes | Record creation timestamp |
| updated_at | TEXT | Yes | Record last update timestamp |

### Validation Rules
- `ticker` must be uppercase and non-empty
- `shares` must be greater than or equal to 0
- `cost_basis_per_share`, if present, must be greater than or equal to 0
- `target_weight`, if present, must satisfy `0 <= target_weight <= 1`
- if multiple positions per ticker are ever needed in later versions, this table must be redesigned; V1 assumes one net position per ticker

### Notes
- cash is not stored as a ticker in this table in V1
- cash allocation will be treated as a portfolio parameter in optimization logic, not as a market-priced instrument

---

## 4.2 `watchlist_items`

### Purpose
Stores tickers the user wants to monitor without necessarily holding them.

### Grain
One row per watchlist ticker.

### Primary Key
- `watchlist_id`

### Uniqueness
- unique on `ticker`

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| watchlist_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| priority | INTEGER | No | Optional monitoring priority |
| thesis_note | TEXT | No | Optional note about why it is being watched |
| is_active | INTEGER | Yes | 1 = active, 0 = inactive |
| created_at | TEXT | Yes | Record creation timestamp |
| updated_at | TEXT | Yes | Record last update timestamp |

### Validation Rules
- `ticker` must be uppercase and non-empty
- `priority`, if present, should be a positive integer
- a ticker may exist both in portfolio and watchlist

---

## 4.3 `asset_metadata`

### Purpose
Stores descriptive information about supported instruments.

### Grain
One row per ticker.

### Primary Key
- `ticker`

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| ticker | TEXT | Yes | Canonical ticker |
| company_name | TEXT | No | Issuer/company name |
| asset_type | TEXT | Yes | Expected values in V1: `stock`, `benchmark_etf` |
| exchange | TEXT | No | Primary exchange |
| currency | TEXT | No | Expected to be `USD` in V1 |
| sector | TEXT | No | Sector classification |
| industry | TEXT | No | Industry classification |
| country | TEXT | No | Country of listing/incorporation if available |
| is_supported_v1 | INTEGER | Yes | 1 = supported by V1 rules |
| source | TEXT | Yes | Provider name |
| last_updated_at | TEXT | Yes | Last provider refresh timestamp |

### Validation Rules
- `ticker` must be uppercase
- `asset_type` must be one of:
  - `stock`
  - `benchmark_etf`
- `currency`, if present, should be `USD`
- `is_supported_v1` must be 0 or 1

### Notes
- portfolio assets in V1 should be `stock`
- `SPY` and `QQQ` may be stored as `benchmark_etf`

---

## 4.4 `prices_daily`

### Purpose
Stores normalized daily OHLCV price history.

### Grain
One row per ticker per trading date.

### Primary Key
- composite unique key on (`ticker`, `price_date`)

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| ticker | TEXT | Yes | Canonical ticker |
| price_date | TEXT | Yes | Trading date in `YYYY-MM-DD` |
| open_price | REAL | No | Daily open |
| high_price | REAL | No | Daily high |
| low_price | REAL | No | Daily low |
| close_price | REAL | Yes | Daily close |
| adjusted_close_price | REAL | No | Adjusted close if provided |
| volume | REAL | No | Daily volume |
| dividend_amount | REAL | No | Cash dividend amount for that date if available |
| split_coefficient | REAL | No | Split factor if available |
| source | TEXT | Yes | Provider name |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- `ticker` must exist in `asset_metadata` before analytics use
- `price_date` must be valid date string
- `close_price` must be strictly greater than 0
- `open_price`, `high_price`, `low_price`, if present, must be greater than 0
- `volume`, if present, must be greater than or equal to 0
- if `adjusted_close_price` is missing, analytics must define fallback behavior explicitly
- duplicate (`ticker`, `price_date`) rows are forbidden

### Notes
- daily returns in analytics should prefer `adjusted_close_price` when available
- if only `close_price` is available, that fallback must be documented in metric definitions

---

## 4.5 `benchmark_series`

### Purpose
Optional convenience table for benchmark history if the implementation wants to separate benchmarks from general price storage.

### V1 Decision
Not required as a separate table if benchmarks are stored in `prices_daily`.

### Rule
Preferred V1 implementation:
- store `SPY` and `QQQ` in `asset_metadata` and `prices_daily`
- do not create a separate benchmark table unless there is a strong implementation need

---

## 4.6 `financial_statements_annual`

### Purpose
Stores normalized annual financial statement line items for DCF input and basic company analysis.

### Grain
One row per ticker per fiscal year per statement type.

### Primary Key
- `statement_row_id`

### Recommended Uniqueness
- unique on (`ticker`, `fiscal_year`, `statement_type`, `line_item`)

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| statement_row_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| fiscal_year | INTEGER | Yes | Fiscal year |
| fiscal_period_end | TEXT | No | Fiscal period end date |
| statement_type | TEXT | Yes | `income_statement`, `balance_sheet`, `cash_flow` |
| line_item | TEXT | Yes | Canonical line item name |
| value_usd | REAL | No | Value normalized to USD |
| source | TEXT | Yes | Provider name |
| source_label | TEXT | No | Raw provider line label if useful |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- `statement_type` must be one of:
  - `income_statement`
  - `balance_sheet`
  - `cash_flow`
- `line_item` must be canonicalized before storage
- if a provider returns values in non-USD units or scaling, ingestion must normalize or explicitly fail
- line items must not be stored with provider-specific naming chaos in the canonical field

### Canonical Line Items for V1
At minimum, the ingestion layer should support these canonical line items where available:

**Income statement**
- `revenue`
- `operating_income`
- `ebit`
- `income_before_tax`
- `income_tax_expense`
- `net_income`
- `diluted_shares_outstanding`

**Balance sheet**
- `cash_and_equivalents`
- `total_debt`
- `current_assets`
- `current_liabilities`
- `net_working_capital`
- `ppe_net`

**Cash flow**
- `depreciation_and_amortization`
- `capital_expenditures`
- `cash_from_operations`

### Notes
- DCF logic must not depend on exotic line items in V1
- if required line items are missing, valuation should fail gracefully

---

## 4.7 `financial_statements_quarterly`

### Purpose
Stores normalized quarterly financial statement line items for future extensions and basic monitoring.

### Grain
One row per ticker per fiscal quarter per statement type per line item.

### Primary Key
- `statement_row_id`

### Recommended Uniqueness
- unique on (`ticker`, `fiscal_period_end`, `statement_type`, `line_item`)

### Columns
Same schema as annual, replacing `fiscal_year` logic with quarter granularity.

| Column | Type | Required | Description |
|---|---|---:|---|
| statement_row_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| fiscal_year | INTEGER | Yes | Fiscal year |
| fiscal_quarter | INTEGER | Yes | Quarter number 1 to 4 |
| fiscal_period_end | TEXT | Yes | Period end date |
| statement_type | TEXT | Yes | Statement family |
| line_item | TEXT | Yes | Canonical line item name |
| value_usd | REAL | No | Value normalized to USD |
| source | TEXT | Yes | Provider name |
| source_label | TEXT | No | Raw provider label |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- `fiscal_quarter` must be 1, 2, 3, or 4
- same canonicalization rules as annual statements apply

### Notes
- quarterly statements are not mandatory for first DCF implementation, but the schema is defined now to avoid later schema drift

---

## 4.8 `filings`

### Purpose
Stores structured filing records for supported companies.

### Grain
One row per filing entry.

### Primary Key
- `filing_id`

### Recommended Uniqueness
- unique on (`ticker`, `filing_date`, `form_type`, `accession_number`) where available

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| filing_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| filing_date | TEXT | Yes | Filing date |
| form_type | TEXT | Yes | Example: `10-K`, `10-Q`, `8-K` |
| accession_number | TEXT | No | Filing accession identifier |
| filing_title | TEXT | No | Title or description |
| filing_url | TEXT | No | Reference URL |
| source | TEXT | Yes | Provider name, typically SEC |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- `form_type` must be non-empty
- `filing_date` must be valid
- duplicated filings should be collapsed using accession number when available

### Notes
- this table is for monitoring, not document parsing
- advanced filing extraction is out of scope for V1

---

## 4.9 `earnings_events`

### Purpose
Stores structured earnings-related event dates where available.

### Grain
One row per ticker per event date.

### Primary Key
- `earnings_event_id`

### Recommended Uniqueness
- unique on (`ticker`, `event_date`, `event_type`)

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| earnings_event_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| event_date | TEXT | Yes | Event date |
| event_type | TEXT | Yes | Example: `earnings_report`, `earnings_call`, `earnings_estimate` |
| fiscal_period_label | TEXT | No | Example: `Q1 2026` |
| source | TEXT | Yes | Provider name |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- `event_type` must be non-empty
- `event_date` must be valid

---

## 4.10 `dividend_events`

### Purpose
Stores dividend-related events separate from the price history convenience field.

### Grain
One row per ticker per declared dividend event.

### Primary Key
- `dividend_event_id`

### Recommended Uniqueness
- unique on (`ticker`, `ex_date`, `cash_amount`)

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| dividend_event_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| declaration_date | TEXT | No | Declaration date |
| ex_date | TEXT | No | Ex-dividend date |
| record_date | TEXT | No | Record date |
| payment_date | TEXT | No | Payment date |
| cash_amount | REAL | No | Dividend cash amount per share |
| source | TEXT | Yes | Provider name |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- at least one event date should exist for a valid dividend row
- `cash_amount`, if present, must be greater than or equal to 0

---

## 4.11 `insider_activity`

### Purpose
Stores structured insider trading/activity records where available.

### Grain
One row per insider activity event.

### Primary Key
- `insider_activity_id`

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| insider_activity_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| insider_name | TEXT | No | Insider name |
| relation | TEXT | No | Role or relationship |
| transaction_date | TEXT | No | Transaction date |
| transaction_type | TEXT | No | Buy, sell, award, etc. |
| shares | REAL | No | Number of shares involved |
| price_per_share | REAL | No | Price per share if available |
| total_value | REAL | No | Total notional if available |
| source | TEXT | Yes | Provider name |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- rows with no date and no transaction type are not useful and should be rejected
- numeric fields, if present, must be greater than or equal to 0

### Notes
- semantics vary by provider; ingestion must preserve enough context to avoid false precision

---

## 4.12 `headlines`

### Purpose
Stores basic news headline records for awareness and monitoring.

### Grain
One row per headline item.

### Primary Key
- `headline_id`

### Recommended Uniqueness
- unique on (`ticker`, `published_at`, `headline_text`)

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| headline_id | INTEGER | Yes | Surrogate primary key |
| ticker | TEXT | Yes | Canonical ticker |
| published_at | TEXT | Yes | Publication timestamp |
| source_name | TEXT | No | News source name |
| headline_text | TEXT | Yes | Headline title |
| article_url | TEXT | No | URL if available |
| summary_text | TEXT | No | Short summary if available |
| source | TEXT | Yes | Provider name |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- `headline_text` must be non-empty
- `published_at` must be valid
- duplicates should be collapsed when possible

### Notes
- this is intentionally basic in V1
- no sentiment scoring in V1
- no thesis classification in V1

---

## 4.13 `macro_series`

### Purpose
Stores macroeconomic or rate series used by analytics or valuation.

### Grain
One row per macro series per date.

### Primary Key
- `macro_row_id`

### Recommended Uniqueness
- unique on (`series_code`, `observation_date`)

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| macro_row_id | INTEGER | Yes | Surrogate primary key |
| series_code | TEXT | Yes | Example: `DGS10`, `DTB3`, etc. |
| series_name | TEXT | No | Human-readable label |
| observation_date | TEXT | Yes | Observation date |
| value | REAL | No | Numeric observed value |
| units | TEXT | No | Units label |
| source | TEXT | Yes | Provider name, usually FRED |
| last_updated_at | TEXT | Yes | Last refresh timestamp |

### Validation Rules
- `series_code` must be non-empty
- `observation_date` must be valid
- numeric missing values should be stored as null only if the provider marks them missing

### Notes
- V1 macro usage should remain minimal and explicit

---

## 4.14 `refresh_log`

### Purpose
Tracks refresh jobs for visibility and debugging.

### Grain
One row per refresh task execution.

### Primary Key
- `refresh_id`

### Columns

| Column | Type | Required | Description |
|---|---|---:|---|
| refresh_id | INTEGER | Yes | Surrogate primary key |
| job_name | TEXT | Yes | Example: `refresh_prices`, `refresh_filings` |
| started_at | TEXT | Yes | Start timestamp |
| finished_at | TEXT | No | Finish timestamp |
| status | TEXT | Yes | `success`, `partial_success`, `failed` |
| rows_inserted | INTEGER | No | Count inserted |
| rows_updated | INTEGER | No | Count updated |
| error_message | TEXT | No | Error details if failed |
| source | TEXT | No | Related provider |
| context_json | TEXT | No | Optional serialized context |

### Validation Rules
- `status` must be one of:
  - `success`
  - `partial_success`
  - `failed`

---

## 5. Input File Contracts

## 5.1 Portfolio Import File

### File Type
CSV

### Purpose
Allows the user to load current holdings into the system.

### Required Columns
- `ticker`
- `shares`

### Optional Columns
- `cost_basis_per_share`
- `target_weight`
- `notes`

### Example

```csv
ticker,shares,cost_basis_per_share,target_weight,notes
AAPL,15,180.50,0.20,Core position
MSFT,10,410.00,0.20,High quality
NVDA,5,950.00,0.10,High volatility
````

### Validation Rules

* `ticker` required, uppercase after normalization
* `shares` required, numeric, `>= 0`
* `cost_basis_per_share`, if present, numeric, `>= 0`
* `target_weight`, if present, numeric, `0 <= x <= 1`
* duplicated tickers in the import file must either:

  * be rejected, or
  * be aggregated before insert

### V1 Decision

Preferred behavior:

* reject duplicate tickers in the same upload with a clear error

---

## 5.2 Watchlist Import File

### File Type

CSV

### Required Columns

* `ticker`

### Optional Columns

* `priority`
* `thesis_note`

### Example

```csv
ticker,priority,thesis_note
AMZN,1,Large cap platform
GOOGL,2,Watch for valuation
META,1,High profitability
```

### Validation Rules

* `ticker` required
* duplicate tickers should be rejected
* `priority`, if present, must be positive integer

---

## 6. Data Flow Rules

## 6.1 Provider to Storage

Providers may return messy or provider-specific payloads.

Before writing to canonical tables, the ingestion layer must:

1. normalize ticker
2. normalize dates
3. normalize units
4. map fields to canonical names
5. attach source and refresh timestamp
6. validate contract compliance

No raw provider payload should be treated as canonical application data.

## 6.2 Storage to Analytics

Analytics modules must consume only canonical tables or repository outputs built on canonical tables.

Analytics must not:

* call external APIs directly
* parse provider-native payloads
* guess missing values silently

## 6.3 Storage to UI

UI modules must read already-prepared service outputs or canonical repository outputs.

UI must not:

* recompute core analytics independently
* create alternate definitions of metrics
* bypass repository validation

## 6.4 Storage to Valuation

Valuation modules must consume:

* canonical financial statement tables
* canonical metadata
* canonical macro tables if needed
* explicit user assumptions

Valuation must not directly consume raw provider JSON.

---

## 7. Data Integrity Rules

### 7.1 Duplicate Prevention

The system must prevent duplicate rows in all time-series and event tables using composite uniqueness where appropriate.

### 7.2 Required Metadata

No analytically supported ticker should exist in the portfolio or watchlist without a corresponding `asset_metadata` record after refresh.

### 7.3 Missing Price Data

If a portfolio ticker lacks enough price history for a requested analysis window:

* the system must surface that explicitly
* the ticker may be excluded from the specific computation
* exclusion must be visible to the user

### 7.4 Missing Financial Data

If required DCF line items are missing:

* the system must refuse to produce a DCF result
* the failure reason must be explicit

### 7.5 Unsupported Assets

If a ticker resolves to a non-supported asset for V1:

* it may be stored in metadata for reference
* but it must be flagged as unsupported for portfolio analytics and valuation

---

## 8. Canonical Enums for V1

## 8.1 `asset_type`

Allowed values:

* `stock`
* `benchmark_etf`

## 8.2 `statement_type`

Allowed values:

* `income_statement`
* `balance_sheet`
* `cash_flow`

## 8.3 `refresh_log.status`

Allowed values:

* `success`
* `partial_success`
* `failed`

## 8.4 `earnings_events.event_type`

Suggested values:

* `earnings_report`
* `earnings_call`
* `earnings_estimate`

No other enum is strictly frozen for V1 unless implementation requires it.

---

## 9. Repository Interface Expectations

The storage/repository layer should expose at least the following read/write responsibilities:

### Portfolio

* insert/update portfolio positions
* list active portfolio positions
* deactivate position

### Watchlist

* insert/update watchlist items
* list active watchlist items
* deactivate watchlist item

### Prices

* upsert daily prices
* get price history by ticker and date range
* get aligned close/adjusted close series for analytics

### Metadata

* upsert asset metadata
* get metadata by ticker
* list supported assets

### Financials

* upsert annual statement rows
* upsert quarterly statement rows
* retrieve normalized financials for valuation

### Events

* upsert filings
* upsert earnings events
* upsert dividend events
* upsert insider activity
* upsert headlines

### Macro

* upsert macro series observations
* retrieve series by code and date range

---

## 10. Minimal Required Data for Each Major Workflow

## 10.1 Portfolio Analytics

Minimum required:

* active positions in `portfolio_positions`
* matching price history in `prices_daily`
* matching metadata in `asset_metadata`

## 10.2 Benchmark Comparison

Minimum required:

* benchmark ticker (`SPY` or `QQQ`) in `asset_metadata`
* benchmark history in `prices_daily`

## 10.3 Optimization

Minimum required:

* sufficient historical prices for portfolio assets
* sector data in `asset_metadata`
* current holdings from `portfolio_positions`

## 10.4 DCF

Minimum required:

* supported ticker in `asset_metadata`
* enough annual financial statement rows
* user assumptions supplied explicitly

## 10.5 Event Monitoring

Minimum required:

* ticker exists in portfolio or watchlist
* relevant event tables populated

---

## 11. Schema Change Policy

Any schema change that affects:

* table names,
* column names,
* column semantics,
* required fields,
* canonical enums,
* uniqueness constraints

must be reflected first in this document before implementation is considered valid.

---

## 12. V1 Implementation Notes

For V1, the contracts are intentionally conservative.

The system should favor:

* fewer canonical fields,
* explicit validation,
* graceful failure,
* clear unsupported cases

over:

* broad but unreliable coverage,
* silent coercion,
* hidden assumptions,
* provider-specific shortcuts.

```


