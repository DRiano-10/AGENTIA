from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


st.set_page_config(
    page_title="Finance Portfolio Analysis MVP",
    layout="wide",
)

st.title("Finance Portfolio Analysis MVP")
st.caption(
    "A local-first Streamlit app for deterministic U.S. equity analytics, optimization, and FCFF DCF."
)

st.markdown(
    """
Use this MVP to work from canonical SQLite data and deterministic valuation and optimization
backends. Portfolio and benchmark pages use stored positions, metadata, and refreshed daily
prices. Optimization stays inside the current active holdings universe, and DCF is fully
manual and assumption-driven in V1.
"""
)

st.subheader("Available Pages")
top_row_col1, top_row_col2, top_row_col3 = st.columns(3)
bottom_row_col1, bottom_row_col2 = st.columns(2)

with top_row_col1:
    st.subheader("Portfolio Overview")
    st.markdown(
        """
- portfolio cumulative return
- annualized volatility and max drawdown
- sector and weight breakdowns from stored SQLite data
"""
    )

with top_row_col2:
    st.subheader("Benchmark Comparison")
    st.markdown(
        """
- portfolio vs `SPY` or `QQQ`
- excess return snapshot
- normalized comparison using refreshed price history
"""
    )

with top_row_col3:
    st.subheader("Watchlist")
    st.markdown(
        """
- active watchlist names
- monitoring priority and thesis notes
- CSV-driven watchlist review in read-only V1 form
"""
    )

with bottom_row_col1:
    st.subheader("Optimization")
    st.markdown(
        """
- minimum variance or maximum Sharpe
- simple weight and cash constraints
- advisory rebalance view for active holdings
"""
    )

with bottom_row_col2:
    st.subheader("DCF")
    st.markdown(
        """
- manual single-company FCFF DCF
- five-year explicit forecast and terminal value
- assumption-driven valuation output for V1
"""
    )

st.subheader("How To Use This App")
st.markdown(
    """
1. Initialize the database.
2. Load your portfolio and optional watchlist CSV files.
3. Refresh prices so analytics and optimization have stored daily history.
4. Review analytics, optimization, and DCF outputs in the Streamlit pages.
"""
)
st.code(
    "python -m scripts.init_db\n"
    "python -m scripts.load_portfolio <csv_path>\n"
    "python -m scripts.load_watchlist <csv_path>\n"
    "python -m scripts.refresh_prices --start-date 2025-01-01",
    language="bash",
)
st.caption(
    "DCF does not require stored market data in V1. Use the DCF page for manual assumptions "
    "or the CLI with `python -m scripts.run_dcf <json_path>`."
)

st.info(
    "Status: this is a deterministic, local-first V1 MVP. No trade execution, editing "
    "workflows, scenario engines, or AI-driven decisions are included in the UI."
)
