"""KPI calculations, filtering, grouping, reconciliation and data-driven insights.

All functions expect a frame that has already passed through convert_to_inr().
Cancelled jobs are excluded from financial totals and job counts.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.currency import RateTable, convert_to_inr

MULTI_FILTERS = ["month", "zone", "branch", "salesperson", "mode", "direction", "status", "customer"]
SUSPECT = "suspect_amount"


def add_month(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.assign(month=frame.booking_date.dt.strftime("%Y-%m").fillna("Unknown"))


def apply_filters(frame: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Empty selections mean 'all'. Months are booking months."""
    mask = pd.Series(True, index=frame.index)
    for key in MULTI_FILTERS:
        if filters.get(key):
            mask &= frame[key].isin(filters[key])
    if filters.get("date_from"):
        mask &= frame.booking_date >= pd.Timestamp(filters["date_from"])
    if filters.get("date_to"):
        mask &= frame.booking_date <= pd.Timestamp(filters["date_to"])
    if filters.get("min_revenue") is not None:
        mask &= frame.revenue_inr >= filters["min_revenue"]
    if filters.get("max_revenue") is not None:
        mask &= frame.revenue_inr <= filters["max_revenue"]
    if filters.get("exclude_suspect"):
        mask &= ~frame["issue_flags"].str.contains(SUSPECT)
    return frame[mask]


def active(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[frame.status != "Cancelled"]


def gp_percent(gross_profit, revenue):
    if revenue is None or gross_profit is None or pd.isna(revenue) or revenue == 0:
        return None
    return float(gross_profit / revenue * 100)


def payment_days(frame: pd.DataFrame) -> pd.Series:
    jobs = active(frame)
    days = (jobs.payment_date - jobs.invoice_date).dt.days
    return days[days >= 0]


def kpis(frame: pd.DataFrame) -> dict:
    jobs = active(frame)
    money = jobs.dropna(subset=["revenue", "cost"])
    # A missing exchange rate makes the INR total unknown, not partial.
    unconverted = int(money.fx_rate.isna().sum())
    revenue = cost = profit = None
    if not unconverted:
        revenue, cost = float(money.revenue_inr.sum()), float(money.cost_inr.sum())
        profit = revenue - cost
    days = payment_days(frame)
    return {
        "revenue": revenue, "cost": cost, "gross_profit": profit,
        "gp_percent": gp_percent(profit, revenue), "jobs": int(jobs.job_no.nunique()),
        "avg_payment_days": float(days.mean()) if len(days) else None,
        "paid_invoices": int(len(days)), "unconverted_rows": unconverted,
    }


def group_performance(frame: pd.DataFrame, by: str | list[str]) -> pd.DataFrame:
    jobs = active(frame).dropna(subset=["revenue", "cost"])
    keys = [by] if isinstance(by, str) else list(by)
    if jobs.empty:
        return pd.DataFrame(columns=keys + ["revenue", "cost", "gross_profit", "gp_percent",
                                            "jobs", "negative_jobs", "rank"])
    grouped = jobs.assign(negative=jobs.gp_inr < 0, unknown=jobs.fx_rate.isna()).groupby(keys)
    out = grouped.agg(revenue=("revenue_inr", "sum"), cost=("cost_inr", "sum"),
                      jobs=("job_no", "nunique"), negative_jobs=("negative", "sum"),
                      unknown=("unknown", "sum")).reset_index()
    out.loc[out.unknown > 0, ["revenue", "cost"]] = np.nan
    out["gross_profit"] = out.revenue - out.cost
    out["gp_percent"] = out.gross_profit / out.revenue.replace(0, np.nan) * 100
    out = out.drop(columns="unknown").sort_values("revenue", ascending=False, ignore_index=True)
    out["rank"] = np.arange(1, len(out) + 1)
    return out


def reconcile(frame: pd.DataFrame) -> pd.DataFrame:
    """Check that grouped totals equal the row-level KPI totals."""
    totals = kpis(frame)
    rows = []
    for dimension in ["month", "zone", "branch", "salesperson", "mode", "direction"]:
        grouped = group_performance(frame, dimension)
        for metric in ["revenue", "gross_profit", "jobs"]:
            expected, got = totals[metric], grouped[metric].sum(min_count=1)
            if expected is None:
                ok = None
            else:
                ok = bool(abs(expected - (0 if pd.isna(got) else got)) < 0.01)
            rows.append({"dimension": dimension, "metric": metric, "kpi_total": expected,
                         "grouped_total": got, "reconciles": ok})
    return pd.DataFrame(rows)


def before_after(raw: pd.DataFrame, cleaned: pd.DataFrame, table: RateTable) -> dict:
    """Raw-as-recorded totals against cleaned operational totals, with an explaining bridge."""
    source = raw.assign(currency=raw.currency.astype(str).str.strip().str.upper(),
                        revenue=pd.to_numeric(raw.revenue, errors="coerce"),
                        cost=pd.to_numeric(raw.cost, errors="coerce"))
    source = convert_to_inr(source, table)
    cleaned = convert_to_inr(cleaned, table)

    def total(frame):
        if frame.fx_rate.isna().any():
            return None, None
        return float(frame.revenue_inr.sum()), float(frame.gp_inr.sum())

    duplicates = source[source.duplicated(subset=[c for c in raw.columns if c != "source_row"])]
    cancelled = cleaned[cleaned.status == "Cancelled"]
    suspects = active(cleaned)[active(cleaned)["issue_flags"].str.contains(SUSPECT)]
    steps = [("Raw source (every row, as recorded)", total(source)),
             ("Less: exact duplicate rows", _negate(total(duplicates))),
             ("Less: cancelled jobs", _negate(total(cancelled))),
             ("Cleaned operational total", total(active(cleaned).dropna(subset=["revenue", "cost"])))]
    native = pd.DataFrame({
        "raw_revenue": source.groupby("currency").revenue.sum(),
        "raw_gross_profit": source.revenue.sub(source.cost).groupby(source.currency).sum(),
        "clean_revenue": active(cleaned).groupby("currency").revenue.sum(),
        "clean_gross_profit": active(cleaned).revenue.sub(active(cleaned).cost)
                              .groupby(active(cleaned).currency).sum(),
    }).reset_index()
    clean_total = steps[-1][1]
    without = total(active(cleaned)[~active(cleaned)["issue_flags"].str.contains(SUSPECT)]
                    .dropna(subset=["revenue", "cost"]))
    return {
        "bridge": pd.DataFrame([{"step": s, "revenue": v[0], "gross_profit": v[1]} for s, v in steps]),
        "before": steps[0][1], "after": clean_total, "native": native,
        "suspect_count": int(len(suspects)), "after_without_suspects": without,
    }


def _negate(values):
    return tuple(None if v is None else -v for v in values)


def money(value: float) -> str:
    """Crore above 1 crore, otherwise lakh."""
    return f"₹{value / 1e7:,.2f} Cr" if abs(value) >= 1e7 else f"₹{value / 1e5:,.2f} L"


def insights(frame: pd.DataFrame, overdue: pd.DataFrame) -> list[str]:
    """Plain statements computed from the filtered rows; nothing is model-generated."""
    zones, sales = group_performance(frame, "zone"), group_performance(frame, "salesperson")
    if zones.empty or zones.revenue.isna().any() or sales.revenue.isna().any():
        return []
    top_rev, top_gp = zones.iloc[0], zones.loc[zones.gross_profit.idxmax()]
    best = sales.loc[sales.gross_profit.idxmax()]
    total = zones.revenue.sum()
    notes = [
        f"Highest revenue zone: {top_rev.zone} ({money(top_rev.revenue)}, "
        f"{top_rev.revenue / total * 100:.1f}% of revenue shown).",
        f"Highest gross profit zone: {top_gp.zone} ({money(top_gp.gross_profit)}).",
        f"Top salesperson by gross profit: {best.salesperson} ({money(best.gross_profit)}, "
        f"{int(best.jobs)} jobs).",
    ]
    branches = group_performance(frame, "branch")
    worst = branches.loc[branches.negative_jobs.idxmax()]
    if worst.negative_jobs:
        tied = branches[branches.negative_jobs == worst.negative_jobs].branch
        notes.append(f"Most negative-margin jobs: {', '.join(tied)} ({int(worst.negative_jobs)} each)."
                     if len(tied) > 1 else
                     f"Most negative-margin jobs: {worst.branch} ({int(worst.negative_jobs)}).")
    if len(overdue) and overdue.amount_inr.notna().all():
        notes.append(f"Unpaid beyond 60 days: {len(overdue)} invoices, {money(overdue.amount_inr.sum())}.")
    months = group_performance(frame, "month").sort_values("month")
    if len(months) > 1:
        prev, last = months.iloc[-2], months.iloc[-1]
        change = (last.revenue / prev.revenue - 1) * 100
        notes.append(f"Booking revenue {last.month} vs {prev.month}: {change:+.1f}% "
                     "(the latest month may be incomplete).")
    return notes
