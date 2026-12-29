"""Formatted tables and CSV downloads."""
import streamlit as st

from src.reporting import safe_csv

MONEY = {"revenue": "Revenue (INR)", "cost": "Cost (INR)", "gross_profit": "Gross profit (INR)",
         "amount_inr": "Amount (INR)", "revenue_inr": "Revenue (INR)", "cost_inr": "Cost (INR)",
         "gp_inr": "GP (INR)"}


def show(frame, height: int | None = None, empty: str = "No records match the current filters.") -> None:
    if frame.empty:
        st.info(empty)
        return
    config = {k: st.column_config.NumberColumn(v, format="%,.0f") for k, v in MONEY.items()
              if k in frame.columns}
    if "gp_percent" in frame.columns:
        config["gp_percent"] = st.column_config.NumberColumn("GP %", format="%.2f%%")
    kwargs = {"height": height} if height else {}
    st.dataframe(frame, width="stretch", hide_index=True, column_config=config, **kwargs)


def download(label: str, frame, filename: str, key: str) -> None:
    st.download_button(label, safe_csv(frame), filename, "text/csv", key=key, disabled=frame.empty)
