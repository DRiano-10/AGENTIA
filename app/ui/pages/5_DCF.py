from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.dcf_service import DCFService


st.set_page_config(page_title="DCF", layout="wide")

st.title("DCF")
st.caption(
    "Run a deterministic, assumption-driven single-company FCFF DCF using the existing V1 backend."
)

st.markdown(
    """
Enter manual assumptions below to value one company at a time. This page is advisory only,
does not save inputs, and does not auto-fill from APIs or filings.
"""
)
st.info(
    "All percentage inputs must be entered as decimals. Example: `0.10` means 10%. "
    "This page does not persist assumptions in V1."
)
st.caption(
    "If you prefer the CLI, run `python -m scripts.run_dcf <json_path>` from the repo root "
    "with a local JSON assumptions file."
)

service = DCFService()

with st.form("dcf_inputs_form"):
    st.subheader("Manual Assumptions")

    st.subheader("Company Identity")
    identity_col1, identity_col2 = st.columns(2)
    ticker = identity_col1.text_input("Ticker", value="ACME")
    company_name = identity_col2.text_input("Company Name", value="Acme Corp.")

    st.subheader("Base Financial Inputs")
    base_col1, base_col2, base_col3 = st.columns(3)
    revenue_0 = base_col1.number_input(
        "Revenue (Year 0)",
        min_value=0.0,
        value=100.0,
        step=10.0,
        format="%.2f",
    )
    ebit_margin = base_col2.number_input(
        "EBIT Margin",
        min_value=-1.0,
        max_value=1.0,
        value=0.20,
        step=0.01,
        format="%.4f",
    )
    tax_rate = base_col3.number_input(
        "Tax Rate",
        min_value=0.0,
        max_value=1.0,
        value=0.25,
        step=0.01,
        format="%.4f",
    )

    percent_col1, percent_col2, percent_col3 = st.columns(3)
    da_percent_revenue = percent_col1.number_input(
        "D&A % of Revenue",
        min_value=0.0,
        max_value=1.0,
        value=0.03,
        step=0.01,
        format="%.4f",
    )
    capex_percent_revenue = percent_col2.number_input(
        "Capex % of Revenue",
        min_value=0.0,
        max_value=1.0,
        value=0.04,
        step=0.01,
        format="%.4f",
    )
    nwc_percent_revenue = percent_col3.number_input(
        "NWC % of Revenue",
        min_value=-1.0,
        max_value=1.0,
        value=0.10,
        step=0.01,
        format="%.4f",
    )

    st.subheader("Revenue Growth Assumptions")
    growth_col1, growth_col2, growth_col3, growth_col4, growth_col5 = st.columns(5)
    revenue_growth_year_1 = growth_col1.number_input(
        "Year 1 Growth",
        min_value=-0.99,
        max_value=1.0,
        value=0.10,
        step=0.01,
        format="%.4f",
    )
    revenue_growth_year_2 = growth_col2.number_input(
        "Year 2 Growth",
        min_value=-0.99,
        max_value=1.0,
        value=0.08,
        step=0.01,
        format="%.4f",
    )
    revenue_growth_year_3 = growth_col3.number_input(
        "Year 3 Growth",
        min_value=-0.99,
        max_value=1.0,
        value=0.06,
        step=0.01,
        format="%.4f",
    )
    revenue_growth_year_4 = growth_col4.number_input(
        "Year 4 Growth",
        min_value=-0.99,
        max_value=1.0,
        value=0.04,
        step=0.01,
        format="%.4f",
    )
    revenue_growth_year_5 = growth_col5.number_input(
        "Year 5 Growth",
        min_value=-0.99,
        max_value=1.0,
        value=0.03,
        step=0.01,
        format="%.4f",
    )

    st.subheader("Valuation and Equity Bridge Inputs")
    valuation_col1, valuation_col2, valuation_col3 = st.columns(3)
    wacc = valuation_col1.number_input(
        "WACC",
        min_value=0.0,
        max_value=0.99,
        value=0.10,
        step=0.01,
        format="%.4f",
    )
    terminal_growth_rate = valuation_col2.number_input(
        "Terminal Growth Rate",
        min_value=-0.99,
        max_value=0.99,
        value=0.03,
        step=0.01,
        format="%.4f",
    )
    shares_outstanding = valuation_col3.number_input(
        "Shares Outstanding",
        min_value=0.0,
        value=10.0,
        step=1.0,
        format="%.2f",
    )

    bridge_col1, bridge_col2 = st.columns(2)
    cash_and_equivalents = bridge_col1.number_input(
        "Cash and Equivalents",
        min_value=0.0,
        value=20.0,
        step=1.0,
        format="%.2f",
    )
    total_debt = bridge_col2.number_input(
        "Total Debt",
        min_value=0.0,
        value=5.0,
        step=1.0,
        format="%.2f",
    )

    run_dcf = st.form_submit_button("Run DCF", type="primary")

if "dcf_result" not in st.session_state:
    st.session_state["dcf_result"] = None
if "dcf_error" not in st.session_state:
    st.session_state["dcf_error"] = None

if run_dcf:
    payload = {
        "ticker": ticker,
        "company_name": company_name,
        "revenue_0": float(revenue_0),
        "ebit_margin": float(ebit_margin),
        "tax_rate": float(tax_rate),
        "da_percent_revenue": float(da_percent_revenue),
        "capex_percent_revenue": float(capex_percent_revenue),
        "nwc_percent_revenue": float(nwc_percent_revenue),
        "revenue_growth_year_1": float(revenue_growth_year_1),
        "revenue_growth_year_2": float(revenue_growth_year_2),
        "revenue_growth_year_3": float(revenue_growth_year_3),
        "revenue_growth_year_4": float(revenue_growth_year_4),
        "revenue_growth_year_5": float(revenue_growth_year_5),
        "wacc": float(wacc),
        "terminal_growth_rate": float(terminal_growth_rate),
        "cash_and_equivalents": float(cash_and_equivalents),
        "total_debt": float(total_debt),
        "shares_outstanding": float(shares_outstanding),
    }

    try:
        st.session_state["dcf_result"] = service.run_dcf(payload)
        st.session_state["dcf_error"] = None
    except Exception as error:
        st.session_state["dcf_result"] = None
        st.session_state["dcf_error"] = str(error)

error_message = st.session_state.get("dcf_error")
result = st.session_state.get("dcf_result")

if error_message:
    st.error("Unable to run DCF.")
    st.caption(f"Details: {error_message}")
    st.markdown(
        "This page expects manual decimal-based assumptions. Common checks: `revenue_0 > 0`, "
        "`shares_outstanding > 0`, and `wacc > terminal_growth_rate`."
    )
elif result:
    st.subheader("Valuation Summary")
    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col4, metric_col5, metric_col6 = st.columns(3)

    metric_col1.metric("Ticker", str(result["ticker"]))
    metric_col2.metric("Company Name", str(result["company_name"]))
    metric_col3.metric(
        "Enterprise Value",
        f"${float(result['enterprise_value']):,.2f}",
    )
    metric_col4.metric(
        "Equity Value",
        f"${float(result['equity_value']):,.2f}",
    )
    metric_col5.metric(
        "Implied Value Per Share",
        f"${float(result['implied_value_per_share']):,.2f}",
    )
    metric_col6.metric(
        "Terminal Value",
        f"${float(result['terminal_value']):,.2f}",
    )

    st.metric(
        "Present Value of Terminal Value",
        f"${float(result['present_value_terminal_value']):,.2f}",
    )

    st.subheader("Five-Year Forecast")
    st.caption("Forecast rows follow the manual assumptions entered above and the fixed V1 FCFF methodology.")
    forecast_df = pd.DataFrame(result["forecast_rows"])[
        [
            "year",
            "revenue",
            "ebit",
            "nopat",
            "da",
            "capex",
            "nwc",
            "delta_nwc",
            "fcff",
            "present_value_fcff",
        ]
    ].rename(
        columns={
            "year": "Year",
            "revenue": "Revenue",
            "ebit": "EBIT",
            "nopat": "NOPAT",
            "da": "D&A",
            "capex": "Capex",
            "nwc": "NWC",
            "delta_nwc": "Delta NWC",
            "fcff": "FCFF",
            "present_value_fcff": "Present Value FCFF",
        }
    )

    st.dataframe(
        forecast_df.style.format(
            {
                "Revenue": "${:,.2f}",
                "EBIT": "${:,.2f}",
                "NOPAT": "${:,.2f}",
                "D&A": "${:,.2f}",
                "Capex": "${:,.2f}",
                "NWC": "${:,.2f}",
                "Delta NWC": "${:,.2f}",
                "FCFF": "${:,.2f}",
                "Present Value FCFF": "${:,.2f}",
            }
        ),
        width="stretch",
        hide_index=True,
    )
else:
    st.caption(
        "Enter manual assumptions above and click `Run DCF` to view the valuation output. "
        "You can also run the same backend from the CLI with `python -m scripts.run_dcf <json_path>`."
    )
