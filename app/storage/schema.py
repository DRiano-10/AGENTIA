SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS portfolio_positions (
    position_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL UNIQUE,
    shares REAL NOT NULL CHECK (shares >= 0),
    cost_basis_per_share REAL CHECK (cost_basis_per_share >= 0),
    target_weight REAL CHECK (target_weight >= 0 AND target_weight <= 1),
    current_weight_override REAL,
    sector_override TEXT,
    notes TEXT,
    is_active INTEGER NOT NULL CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS watchlist_items (
    watchlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL UNIQUE,
    priority INTEGER CHECK (priority > 0),
    thesis_note TEXT,
    is_active INTEGER NOT NULL CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS asset_metadata (
    ticker TEXT PRIMARY KEY,
    company_name TEXT,
    asset_type TEXT NOT NULL CHECK (asset_type IN ('stock', 'benchmark_etf')),
    exchange TEXT,
    currency TEXT,
    sector TEXT,
    industry TEXT,
    country TEXT,
    is_supported_v1 INTEGER NOT NULL CHECK (is_supported_v1 IN (0, 1)),
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prices_daily (
    ticker TEXT NOT NULL,
    price_date TEXT NOT NULL,
    open_price REAL,
    high_price REAL,
    low_price REAL,
    close_price REAL NOT NULL CHECK (close_price > 0),
    adjusted_close_price REAL,
    volume REAL CHECK (volume >= 0),
    dividend_amount REAL,
    split_coefficient REAL,
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL,
    PRIMARY KEY (ticker, price_date),
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS financial_statements_annual (
    statement_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    fiscal_period_end TEXT,
    statement_type TEXT NOT NULL CHECK (statement_type IN ('income_statement', 'balance_sheet', 'cash_flow')),
    line_item TEXT NOT NULL,
    value_usd REAL,
    source TEXT NOT NULL,
    source_label TEXT,
    last_updated_at TEXT NOT NULL,
    UNIQUE (ticker, fiscal_year, statement_type, line_item),
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS financial_statements_quarterly (
    statement_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    fiscal_quarter INTEGER NOT NULL CHECK (fiscal_quarter IN (1, 2, 3, 4)),
    fiscal_period_end TEXT NOT NULL,
    statement_type TEXT NOT NULL CHECK (statement_type IN ('income_statement', 'balance_sheet', 'cash_flow')),
    line_item TEXT NOT NULL,
    value_usd REAL,
    source TEXT NOT NULL,
    source_label TEXT,
    last_updated_at TEXT NOT NULL,
    UNIQUE (ticker, fiscal_period_end, statement_type, line_item),
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS filings (
    filing_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    filing_date TEXT NOT NULL,
    form_type TEXT NOT NULL,
    accession_number TEXT,
    filing_title TEXT,
    filing_url TEXT,
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL,
    UNIQUE (ticker, filing_date, form_type, accession_number),
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS earnings_events (
    earnings_event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    event_date TEXT NOT NULL,
    event_type TEXT NOT NULL,
    fiscal_period_label TEXT,
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL,
    UNIQUE (ticker, event_date, event_type),
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS dividend_events (
    dividend_event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    declaration_date TEXT,
    ex_date TEXT,
    record_date TEXT,
    payment_date TEXT,
    cash_amount REAL CHECK (cash_amount >= 0),
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL,
    UNIQUE (ticker, ex_date, cash_amount),
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS insider_activity (
    insider_activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    insider_name TEXT,
    relation TEXT,
    transaction_date TEXT,
    transaction_type TEXT,
    shares REAL CHECK (shares >= 0),
    price_per_share REAL CHECK (price_per_share >= 0),
    total_value REAL CHECK (total_value >= 0),
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL,
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS headlines (
    headline_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    published_at TEXT NOT NULL,
    source_name TEXT,
    headline_text TEXT NOT NULL,
    article_url TEXT,
    summary_text TEXT,
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL,
    UNIQUE (ticker, published_at, headline_text),
    FOREIGN KEY (ticker) REFERENCES asset_metadata (ticker)
);

CREATE TABLE IF NOT EXISTS macro_series (
    macro_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    series_code TEXT NOT NULL,
    series_name TEXT,
    observation_date TEXT NOT NULL,
    value REAL,
    units TEXT,
    source TEXT NOT NULL,
    last_updated_at TEXT NOT NULL,
    UNIQUE (series_code, observation_date)
);

CREATE TABLE IF NOT EXISTS refresh_log (
    refresh_id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_name TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('success', 'partial_success', 'failed')),
    rows_inserted INTEGER,
    rows_updated INTEGER,
    error_message TEXT,
    source TEXT,
    context_json TEXT
);

CREATE INDEX IF NOT EXISTS idx_prices_daily_ticker_date
ON prices_daily (ticker, price_date);

CREATE INDEX IF NOT EXISTS idx_filings_ticker_date
ON filings (ticker, filing_date);

CREATE INDEX IF NOT EXISTS idx_earnings_events_ticker_date
ON earnings_events (ticker, event_date);

CREATE INDEX IF NOT EXISTS idx_dividend_events_ticker_ex_date
ON dividend_events (ticker, ex_date);

CREATE INDEX IF NOT EXISTS idx_headlines_ticker_published_at
ON headlines (ticker, published_at);

CREATE INDEX IF NOT EXISTS idx_macro_series_code_date
ON macro_series (series_code, observation_date);
"""