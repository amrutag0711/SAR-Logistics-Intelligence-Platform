"""At-a-glance items for a reader with two minutes: what needs action, and which leaders are fragile."""
from __future__ import annotations

from datetime import date

import pandas as pd

from src import analytics, exceptions


def needs_attention(frame: pd.DataFrame, as_of: date) -> list[dict]:
    """Count and INR value of the three action lists for the filtered rows."""
    lists = [
        ("Unpaid over 60 days", exceptions.overdue_unpaid(frame, as_of), "revenue at risk"),
        ("Negative-margin jobs", exceptions.negative_margin(frame), "gross loss"),
        ("Delivered, not invoiced", exceptions.delivered_not_invoiced(frame), "revenue not billed"),
    ]
    items = []
    for title, table, meaning in lists:
        known = not table.amount_inr.isna().any()
        value = abs(float(table.amount_inr.sum())) if known else None
        items.append({"title": title, "count": len(table), "value": value, "meaning": meaning})
    return items


def _leader(frame: pd.DataFrame, by: str) -> str | None:
    table = analytics.group_performance(frame, by)
    if table.empty or table.gross_profit.isna().any():
        return None
    return str(table.loc[table.gross_profit.idxmax(), by])


def leader_changes(frame: pd.DataFrame) -> list[str]:
    """Say which gross-profit leaders differ once suspected keying errors are left out."""
    suspect = frame["issue_flags"].str.contains(analytics.SUSPECT)
    count = int((suspect & (frame.status != "Cancelled")).sum())
    if not count:
        return []
    notes = []
    for by, label in (("salesperson", "salesperson"), ("zone", "zone")):
        recorded, checked = _leader(frame, by), _leader(frame[~suspect], by)
        if recorded and checked and recorded != checked:
            notes.append(f"Top {label} by gross profit is {recorded} as recorded, but {checked} "
                         f"without the {count} suspected keying errors.")
    return notes