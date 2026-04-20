from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.optimization_service import OptimizationService


st.set_page_config(page_title="Optimization", layout="wide")

st.title("Optimization")
st.caption(
    "Run deterministic V1 portfolio optimization on the active holdings universe stored in SQLite."
)

st.markdown(
    """
Choose a model and simple portfolio constraints, then run the existing optimization backend.
This page is advisory only. Results are constrained by the current active holdings universe,
stored price history, and stored sector metadata.
"""
)
st.info(
    "Optimization expects active portfolio holdings plus refreshed daily prices in SQLite. "
    "All weight inputs below are decimals, so `0.40` means 40%."
)

st.subheader("Model and Constraints")
control_col1, control_col2, control_col3 = st.columns(3)
control_col4, control_col5, control_col6 = st.columns(3)

model_name = control_col1.selectbox(
    "Model",
    options=["min_variance", "max_sharpe"],
    index=0,
)
lookback_days = control_col2.number_input(
    "Lookback Days",
    min_value=60,
    value=252,
    step=1,
)
max_weight_per_asset = control_col3.number_input(
    "Max Weight per Asset",
    min_value=0.01,
    max_value=1.0,
    value=0.40,
    step=0.05,
    format="%.2f",
)
max_weight_per_sector = control_col4.number_input(
    "Max Weight per Sector",
    min_value=0.01,
    max_value=1.0,
    value=0.60,
    step=0.05,
    format="%.2f",
)
min_cash_weight = control_col5.number_input(
    "Min Cash Weight",
    min_value=0.0,
    max_value=0.99,
    value=0.0,
    step=0.05,
    format="%.2f",
)
risk_free_rate = control_col6.number_input(
    "Risk-Free Rate",
    value=0.0,
    step=0.01,
    format="%.4f",
    help="Used by the maximum Sharpe model.",
)

service = OptimizationService()
run_optimization = st.button("Run Optimization", type="primary")

if "optimization_result" not in st.session_state and "optimization_error" not in st.session_state:
    run_optimization = True

if run_optimization:
    try:
        st.session_state["optimization_result"] = service.optimize_portfolio(
            model_name=model_name,
            lookback_days=int(lookback_days),
            max_weight_per_asset=float(max_weight_per_asset),
            max_weight_per_sector=float(max_weight_per_sector),
            min_cash_weight=float(min_cash_weight),
            risk_free_rate=float(risk_free_rate),
        )
        st.session_state["optimization_error"] = None
    except Exception as error:
        st.session_state["optimization_result"] = None
        st.session_state["optimization_error"] = str(error)

error_message = st.session_state.get("optimization_error")
result = st.session_state.get("optimization_result")

if error_message:
    st.error("Unable to run Optimization.")
    st.caption(f"Details: {error_message}")
    st.markdown(
        "Expected inputs: active portfolio positions, stored metadata, and enough refreshed price "
        "history to build aligned daily returns."
    )
    st.code(
        "python -m scripts.init_db\n"
        "python -m scripts.load_portfolio <csv_path>\n"
        "python -m scripts.refresh_prices --start-date 2025-01-01",
        language="bash",
    )
elif result:
    st.info(str(result["interpretation_message"]))

    warning_message = result.get("warning_message")
    if warning_message:
        st.warning(str(warning_message))

    st.subheader("Optimization Summary")
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    metric_col5, metric_col6, metric_col7, metric_col8 = st.columns(4)

    metric_col1.metric("Model Used", str(result["model_name"]))
    metric_col2.metric("Lookback Used", f"{int(result['lookback_days_used'])} days")
    metric_col3.metric(
        "Expected Annual Return",
        f"{float(result['expected_portfolio_return']):.2%}",
    )
    metric_col4.metric(
        "Expected Annual Volatility",
        f"{float(result['expected_portfolio_volatility']):.2%}",
    )
    metric_col5.metric(
        "Expected Sharpe",
        f"{float(result['expected_portfolio_sharpe']):.4f}",
    )
    metric_col6.metric(
        "Cash Weight",
        f"{float(result['cash_weight']):.2%}",
    )
    metric_col7.metric(
        "Included Holdings",
        len(result["current_weights_by_ticker"]),
    )
    metric_col8.metric(
        "Excluded Holdings",
        len(result.get("excluded_tickers_by_reason", {})),
    )

    st.subheader("Constraint Diagnostics")
    diagnostic_col1, diagnostic_col2, diagnostic_col3 = st.columns(3)
    diagnostic_col1.subheader("Binding Asset Caps")
    diagnostic_col1.write(
        ", ".join(result["binding_asset_caps"]) if result["binding_asset_caps"] else "None"
    )
    diagnostic_col2.subheader("Binding Sector Caps")
    diagnostic_col2.write(
        ", ".join(result["binding_sector_caps"]) if result["binding_sector_caps"] else "None"
    )
    diagnostic_col3.subheader("Zero-Weight Assets")
    diagnostic_col3.write(
        ", ".join(result["zero_weight_assets"]) if result["zero_weight_assets"] else "None"
    )

    cash_diagnostic_message = result.get("cash_above_minimum_message")
    if cash_diagnostic_message:
        st.info(str(cash_diagnostic_message))
    else:
        st.caption("Cash is at or near the configured minimum.")

    st.subheader("Allocation Tables")
    st.caption("Compare current weights against the constrained optimal result. All outputs are advisory only.")
    weights_df = pd.DataFrame(
        [
            {
                "Ticker": ticker,
                "Current Weight": float(result["current_weights_by_ticker"][ticker]),
                "Optimal Weight": float(result["optimal_weights_by_ticker"][ticker]),
                "Rebalance Gap": float(result["rebalance_gap_by_ticker"][ticker]),
            }
            for ticker in result["current_weights_by_ticker"]
        ]
    ).sort_values("Optimal Weight", ascending=False)

    sector_df = pd.DataFrame(
        [
            {
                "Sector": sector,
                "Optimal Weight": weight,
            }
            for sector, weight in result["optimal_sector_weights_by_name"].items()
        ]
    ).sort_values("Optimal Weight", ascending=False)

    st.subheader("Ticker Weights")
    st.dataframe(
        weights_df.style.format(
            {
                "Current Weight": "{:.2%}",
                "Optimal Weight": "{:.2%}",
                "Rebalance Gap": "{:.2%}",
            }
        ),
        width="stretch",
        hide_index=True,
    )

    st.subheader("Optimal Sector Weights")
    st.dataframe(
        sector_df.style.format({"Optimal Weight": "{:.2%}"}),
        width="stretch",
        hide_index=True,
    )

    st.subheader("Rebalance Diagnostics")
    move_col1, move_col2 = st.columns(2)

    with move_col1:
        st.subheader("Largest Increases")
        increases_df = pd.DataFrame(result["largest_increases"])
        if increases_df.empty:
            st.write("None")
        else:
            increases_df = increases_df.rename(
                columns={
                    "ticker": "Ticker",
                    "current_weight": "Current Weight",
                    "optimal_weight": "Optimal Weight",
                    "rebalance_gap": "Rebalance Gap",
                }
            )
            st.dataframe(
                increases_df.style.format(
                    {
                        "Current Weight": "{:.2%}",
                        "Optimal Weight": "{:.2%}",
                        "Rebalance Gap": "{:.2%}",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

    with move_col2:
        st.subheader("Largest Decreases")
        decreases_df = pd.DataFrame(result["largest_decreases"])
        if decreases_df.empty:
            st.write("None")
        else:
            decreases_df = decreases_df.rename(
                columns={
                    "ticker": "Ticker",
                    "current_weight": "Current Weight",
                    "optimal_weight": "Optimal Weight",
                    "rebalance_gap": "Rebalance Gap",
                }
            )
            st.dataframe(
                decreases_df.style.format(
                    {
                        "Current Weight": "{:.2%}",
                        "Optimal Weight": "{:.2%}",
                        "Rebalance Gap": "{:.2%}",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

    excluded_tickers_by_reason = result.get("excluded_tickers_by_reason", {})
    if excluded_tickers_by_reason:
        excluded_df = pd.DataFrame(
            [
                {"Ticker": ticker, "Reason": reason}
                for ticker, reason in excluded_tickers_by_reason.items()
            ]
        ).sort_values("Ticker")

        st.subheader("Excluded Holdings")
        st.caption("These names were omitted from optimization because they are unsupported or missing required history.")
        st.dataframe(
            excluded_df,
            width="stretch",
            hide_index=True,
        )
