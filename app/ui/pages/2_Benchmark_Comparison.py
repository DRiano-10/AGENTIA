from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.portfolio_analytics_service import PortfolioAnalyticsService


st.set_page_config(page_title="Benchmark Comparison", layout="wide")

st.title("Benchmark Comparison")
st.caption(
    "Compare normalized portfolio results against one benchmark using stored SQLite data."
)
st.info(
    "This page uses stored portfolio positions, refreshed daily prices, and the selected benchmark "
    "from SQLite. It does not fetch live market data when the page loads."
)

control_col1, control_col2, control_col3 = st.columns(3)

benchmark = control_col1.selectbox(
    "Select Benchmark",
    options=["SPY", "QQQ"],
    index=0,
    key="benchmark_page_selectbox",
)
start_date = control_col2.text_input(
    "Start date (optional, YYYY-MM-DD)",
    value="",
    key="benchmark_start",
)
end_date = control_col3.text_input(
    "End date (optional, YYYY-MM-DD)",
    value="",
    key="benchmark_end",
)
st.caption("Review normalized performance after you load a portfolio and refresh prices.")

service = PortfolioAnalyticsService()

try:
    summary = service.build_summary(
        benchmark_ticker=benchmark,
        start_date=start_date or None,
        end_date=end_date or None,
    )

    st.subheader("Summary")
    metric_col1, metric_col2 = st.columns(2)
    metric_col3, metric_col4 = st.columns(2)
    metric_col1.metric("Benchmark Used", summary["benchmark_ticker"])
    metric_col2.metric(
        "Portfolio Cumulative Return",
        f"{summary['portfolio_cumulative_return']:.2%}",
    )
    metric_col3.metric(
        f"{summary['benchmark_ticker']} Cumulative Return",
        f"{summary['benchmark_cumulative_return']:.2%}",
    )
    metric_col4.metric(
        "Excess Return",
        f"{summary['excess_return_vs_benchmark']:.2%}",
    )

    comparison_chart_df = pd.DataFrame(summary["comparison_value_index"])
    comparison_chart_df["price_date"] = pd.to_datetime(comparison_chart_df["price_date"])
    comparison_chart_df = comparison_chart_df.rename(
        columns={
            "portfolio_value": "Portfolio",
            "benchmark_value": summary["benchmark_ticker"],
        }
    )

    st.subheader("Normalized Performance")
    st.caption("Both series are indexed from the stored aligned return history for the selected range.")
    st.line_chart(
        comparison_chart_df.set_index("price_date"),
        width="stretch",
    )

    comparison_df = pd.DataFrame(
        [
            {
                "Series": "Portfolio",
                "Cumulative Return": summary["portfolio_cumulative_return"],
            },
            {
                "Series": summary["benchmark_ticker"],
                "Cumulative Return": summary["benchmark_cumulative_return"],
            },
            {
                "Series": "Excess vs Benchmark",
                "Cumulative Return": summary["excess_return_vs_benchmark"],
            },
        ]
    )

    st.subheader("Comparison Table")
    st.caption("This table summarizes cumulative portfolio, benchmark, and excess return results.")
    st.dataframe(
        comparison_df.style.format({"Cumulative Return": "{:.2%}"}),
        width="stretch",
        hide_index=True,
    )

    st.subheader("Current Weights Snapshot")
    st.caption("Weights are based on the latest stored prices for active portfolio positions.")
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

except Exception as error:
    st.error("Unable to build Benchmark Comparison.")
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
