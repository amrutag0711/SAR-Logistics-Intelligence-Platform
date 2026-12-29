"""Business and data exceptions, all returned in one common table layout."""
from __future__ import annotations

from datetime import date

import pandas as pd

from config import OVERDUE_DAYS
from src.data_cleaning import ISSUES

COLUMNS = ["job_no", "branch", "salesperson", "customer", "amount_inr", "reason", "relevant_date"]


def default_as_of(frame: pd.DataFrame) -> date:
    """Latest invoice or payment date in the data: the effective extract date."""
    latest = pd.concat([frame.invoice_date, frame.payment_date]).max()
    return date.today() if pd.isna(latest) else latest.date()


def _shape(rows: pd.DataFrame, reason, when: str, amount: str = "revenue_inr") -> pd.DataFrame:
    out = rows[["job_no", "branch", "salesperson", "customer"]].copy()
    out["amount_inr"] = rows[amount]
    out["reason"] = reason
    out["relevant_date"] = rows[when].dt.date
    return out[COLUMNS].reset_index(drop=True)


def negative_margin(frame):
    rows = frame[(frame.status != "Cancelled") & (frame.revenue < frame.cost)]
    reason = [f"Cost exceeds revenue (GP {r.gp_inr:,.0f} INR)"
              + ("; suspected keying error" if "suspect_amount" in r.issue_flags else "")
              for r in rows.itertuples()]
    return _shape(rows, reason, "booking_date", "gp_inr")


def overdue_unpaid(frame, as_of: date, days: int = OVERDUE_DAYS):
    """Strictly more than `days` old and not paid on or before the as-of date."""
    today = pd.Timestamp(as_of)
    age = (today - frame.invoice_date).dt.days
    unpaid = frame.payment_date.isna() | (frame.payment_date > today)
    rows = frame[(frame.status != "Cancelled") & unpaid & (age > days)]
    reason = [f"Unpaid {int(a)} days after invoice" for a in age[rows.index]]
    return _shape(rows, reason, "invoice_date")


def delivered_not_invoiced(frame):
    rows = frame[(frame.status == "Delivered") & frame.invoice_date.isna()]
    return _shape(rows, "Delivered but no invoice date (date shown is booking)", "booking_date")


def invalid_sequences(frame):
    bad_invoice = frame[frame.invoice_date < frame.booking_date]
    bad_payment = frame[frame.payment_date < frame.invoice_date]
    return pd.concat([
        _shape(bad_invoice, "Invoice dated before booking", "invoice_date"),
        _shape(bad_payment, "Payment dated before invoice", "payment_date"),
    ], ignore_index=True)


def missing_financials(frame):
    live = frame.status != "Cancelled"
    rows = frame[live & (frame.revenue.isna() | frame.cost.isna() | frame.fx_rate.isna()
                         | (frame.revenue == 0) | (frame.cost == 0))]
    return _shape(rows, "Missing, zero or unconvertible revenue/cost", "booking_date")


def other_data_issues(frame):
    keys = ["suspect_amount", "zone_mismatch", "name_variant", "cancelled_with_value",
            "date_by_sequence", "ambiguous_date", "conflicting_duplicate", "invalid_category",
            "invalid_date", "missing_value"]
    parts = []
    for key in keys:
        rows = frame[frame["issue_flags"].str.split(", ").apply(lambda f, k=key: k in f)]
        if len(rows):
            parts.append(_shape(rows, ISSUES[key][0], "booking_date"))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=COLUMNS)


def all_exceptions(frame, as_of: date) -> dict[str, pd.DataFrame]:
    return {
        "Negative gross profit": negative_margin(frame),
        "Unpaid over 60 days": overdue_unpaid(frame, as_of),
        "Delivered without invoice": delivered_not_invoiced(frame),
        "Invalid date sequences": invalid_sequences(frame),
        "Missing financial information": missing_financials(frame),
        "Other data-quality exceptions": other_data_issues(frame),
    }
