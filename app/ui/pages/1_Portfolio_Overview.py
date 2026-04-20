from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.portfolio_analytics_service import PortfolioAnalyticsService


st.set_page_config(page_title="Portfolio Overview", layout="wide")

st.title("Portfolio Overview")
st.caption(
    "Review stored portfolio performance, current exposures, and benchmark-relative results from SQLite."
)
st.info(
    "This page reads active portfolio positions, stored metadata, and refreshed daily prices only. "
    "If data is missing, load a portfolio and refresh prices before reviewing analytics."
)

control_col1, control_col2, control_col3 = st.columns(3)

benchmark = control_col1.selectbox(
    "Benchmark",
    options=["SPY", "QQQ"],
    index=0,
)
start_date = control_col2.text_input("Start date (optional, YYYY-MM-DD)", value="")
end_date = control_col3.text_input("End date (optional, YYYY-MM-DD)", value="")
st.caption(
    "Benchmark comparison here uses the same stored price history as the Benchmark Comparison page."
)

service = PortfolioAnalyticsService()

try:
    summary = service.build_summary(
        benchmark_ticker=benchmark,
        start_date=start_date or None,
        end_date=end_date or None,
    )

    st.subheader("Summary")
    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col4, metric_col5, metric_col6 = st.columns(3)
    metric_col1.metric("Positions", summary["positions_count"])
    metric_col2.metric(
        "Portfolio Cumulative Return",
        f"{summary['portfolio_cumulative_return']:.2%}",
    )
    metric_col3.metric(
        "Annualized Volatility",
        "N/A"
        if summary["portfolio_annualized_volatility"] is None
        else f"{summary['portfolio_annualized_volatility']:.2%}",
    )
    metric_col4.metric(
        "Max Drawdown",
        "N/A"
        if summary["portfolio_max_drawdown"] is None
        else f"{summary['portfolio_max_drawdown']:.2%}",
    )
    metric_col5.metric("Benchmark Used", summary["benchmark_ticker"])
    metric_col6.metric(
        "Excess Return vs Benchmark",
        f"{summary['excess_return_vs_benchmark']:.2%}",
    )

    performance_df = pd.DataFrame(summary["portfolio_value_index"])
    performance_df["price_date"] = pd.to_datetime(performance_df["price_date"])
    performance_df = performance_df.rename(columns={"value": "Portfolio"})

    sector_df = pd.DataFrame(
        [
            {"Sector": sector, "Portfolio Weight": weight}
            for sector, weight in summary["sector_exposure"].items()
        ]
    ).sort_values("Portfolio Weight", ascending=False)

    st.subheader("Performance and Exposure")
    st.caption(
        "Charts below are built from stored returns and current SQLite-backed portfolio weights."
    )
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("Portfolio Performance")
        st.line_chart(
            performance_df.set_index("price_date"),
            width="stretch",
        )

    with chart_col2:
        st.subheader("Sector Exposure")
        st.bar_chart(
            sector_df.set_index("Sector"),
            width="stretch",
        )

    st.subheader("Current Weights")
    st.caption("Weights are sorted by current market value using the latest stored prices.")
    weights_df = pd.DataFrame(
        [
            {"Ticker": ticker, "Portfolio Weight": weight}
            for ticker, weight in summary["weights_by_ticker"].items()
        ]
    ).sort_values("Portfolio Weight", ascending=False)

    st.dataframe(
        weights_df.style.format({"Portfolio Weight": "{:.2%}"}),
        width="stretch",
        hide_index=True,
    )

    st.subheader("Sector Table")
    st.dataframe(
        sector_df.style.format({"Portfolio Weight": "{:.2%}"}),
        width="stretch",
        hide_index=True,
    )

except Exception as error:
    st.error("Unable to build Portfolio Overview.")
    st.caption(f"Details: {error}")
    st.markdown(
        "Expected inputs: active portfolio positions plus stored price and metadata history in SQLite."
    )
    st.code(
        "python -m scripts.init_db\n"
        "python -m scripts.load_portfolio <csv_path>\n"
        "python -m scripts.refresh_prices --start-date 2025-01-01",
        language="bash",
    )
