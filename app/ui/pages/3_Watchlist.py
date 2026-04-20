from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.repositories.watchlist_repository import WatchlistRepository


st.set_page_config(page_title="Watchlist", layout="wide")

st.title("Watchlist")
st.caption("Review active watchlist names, monitoring priority, and thesis notes stored in SQLite.")
st.info(
    "Expected CSV usage: `ticker` is required, while `priority` and `thesis_note` are optional. "
    "Load data with `python -m scripts.load_watchlist <csv_path>` before using this page."
)

repository = WatchlistRepository()

try:
    items = repository.list_active_items()

    if not items:
        st.warning("No active watchlist items are stored yet.")
        st.markdown(
            "This page expects rows in the `watchlist_items` table. Load a CSV and refresh the page."
        )
        st.code("python -m scripts.load_watchlist <csv_path>", language="bash")
        st.caption("Example CSV columns: `ticker,priority,thesis_note`")
        st.code(
            "ticker,priority,thesis_note\n"
            "AMZN,1,Large cap platform\n"
            "GOOGL,2,Watch valuation",
            language="csv",
        )
    else:
        st.caption("This is a display-only watchlist view in V1. Editing and alerts are not included.")
        metric_col1, metric_col2 = st.columns(2)
        metric_col1.metric("Active Watchlist Items", len(items))
        metric_col2.metric(
            "Highest Priority",
            min(item.priority for item in items if item.priority is not None)
            if any(item.priority is not None for item in items)
            else "Not set",
        )

        watchlist_df = pd.DataFrame(
            [
                {
                    "Ticker": item.ticker,
                    "Monitoring Priority": item.priority if item.priority is not None else "Not set",
                    "Thesis Note": item.thesis_note or "",
                }
                for item in items
            ]
        )

        st.subheader("Active Watchlist")
        st.caption("Rows are loaded from CSV into SQLite and shown here without additional scoring logic.")
        st.dataframe(
            watchlist_df,
            width="stretch",
            hide_index=True,
        )

except Exception as error:
    st.error("Unable to load Watchlist.")
    st.caption(f"Details: {error}")
    st.code(
        "python -m scripts.init_db\n"
        "python -m scripts.load_watchlist <csv_path>",
        language="bash",
    )
