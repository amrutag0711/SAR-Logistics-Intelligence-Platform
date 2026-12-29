"""Formatted tables and CSV downloads."""
import streamlit as st

from src.reporting import safe_csv

MONEY = {"revenue": "Revenue (INR)", "cost": "Cost (INR)", "gross_profit": "Gross profit (INR)",
         "amount_inr": "Amount (INR)", "revenue_inr": "Revenue (INR)", "cost_inr": "Cost (INR)",
         "gp_inr": "GP (INR)"}


LABELS = {"job_no": "Job no", "branch": "Branch", "zone": "Zone", "salesperson": "Salesperson",
          "customer": "Customer", "reason": "Reason", "relevant_date": "Date", "type": "Type",
          "category": "Category", "rank": "Rank", "revenue_rank": "Revenue rank", "gp_rank": "GP rank",
          "jobs": "Jobs", "negative_jobs": "Loss-making jobs", "booking_date": "Booked", "mode": "Mode",
          "direction": "Direction", "status": "Status", "issue": "Issue", "records": "Records",
          "action": "Action", "return_to_branch": "Return to branch", "example_jobs": "Example jobs",
          "source_row": "Excel row", "field": "Field", "original": "Original", "corrected": "Corrected",
          "step": "Step", "contact": "Contact", "origin": "Origin", "destination": "Destination",
          "expected_volume": "Expected volume", "follow_up_date": "Follow-up", "stage": "Stage",
          "salesperson_name": "Salesperson", "currency": "Currency"}


def show(frame, height: int | None = None, empty: str = "No records match the current filters.") -> None:
    if frame.empty:
        st.info(empty)
        return
    config = {k: st.column_config.NumberColumn(v, format="%,.0f") for k, v in MONEY.items()
              if k in frame.columns}
    config.update({k: st.column_config.Column(v) for k, v in LABELS.items()
                   if k in frame.columns and k not in config})
    if "booking_date" in frame.columns:
        config["booking_date"] = st.column_config.DateColumn("Booked", format="DD MMM YYYY")
    if "gp_percent" in frame.columns:
        config["gp_percent"] = st.column_config.NumberColumn("GP %", format="%.2f%%")
    kwargs = {"height": height} if height else {}
    st.dataframe(frame, width="stretch", hide_index=True, column_config=config, **kwargs)


def download(label: str, frame, filename: str, key: str) -> None:
    st.download_button(label, safe_csv(frame), filename, "text/csv", key=key, disabled=frame.empty)
