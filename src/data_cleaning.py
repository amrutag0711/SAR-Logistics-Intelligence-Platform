"""Deterministic cleaning pipeline with a record-level audit trail.

The raw frame is never modified. Every change, flag or exclusion is written to the audit log.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime

import pandas as pd

from config import (EXPECTED_COLUMNS, SUSPECT_RATIO_HIGH, SUSPECT_RATIO_LOW,
                    VALID_DIRECTIONS, VALID_MODES, VALID_STATUSES)

DATE_COLUMNS = ["booking_date", "invoice_date", "payment_date"]

# issue_type -> (title, action, reason, return_to_branch)
ISSUES: dict[str, tuple[str, str, str, bool]] = {
    "exact_duplicate": ("Exact duplicate rows", "Excluded",
                        "Every field matches an earlier row, so counting it would double revenue.", True),
    "conflicting_duplicate": ("Conflicting duplicate job numbers", "Flagged",
                              "Records disagree; merging automatically could destroy correct data.", True),
    "text_date": ("Dates stored as DD/MM/YYYY text (mixed formats)", "Corrected",
                  "Parsed day-first into real dates; the meaning is unambiguous.", False),
    "swapped_date": ("Excel date cells with day and month swapped", "Corrected",
                     "Reading as stored puts dates outside the data period. Swapping restores it.", True),
    "date_by_sequence": ("Date interpretation resolved by booking/invoice sequence", "Flagged",
                         "Both readings are possible; the one giving a normal invoice lag is used.", True),
    "ambiguous_date": ("Ambiguous date with no invoice to confirm it", "Flagged",
                       "Both readings fall in the data period; the file-wide swap rule is applied.", True),
    "invalid_date": ("Unreadable dates", "Flagged", "Value is not a date; left blank, not guessed.", True),
    "invoice_before_booking": ("Invoice dated before booking", "Flagged",
                               "The sequence is impossible but the correct date is unknown.", True),
    "payment_before_invoice": ("Payment dated before invoice", "Flagged",
                               "Excluded from average payment days until confirmed.", True),
    "name_variant": ("Salesperson name spelling variations", "Corrected",
                     "Only one full name in the same branch matches, so identity is unambiguous.", False),
    "whitespace_case": ("Extra whitespace or inconsistent letter case", "Corrected",
                        "Formatting only; the meaning is unchanged.", False),
    "zone_mismatch": ("Branch assigned to the wrong zone", "Corrected",
                      "At least 90% of the branch's rows use one zone, and its salespeople belong to it.", True),
    "invalid_category": ("Invalid status, mode or direction", "Flagged",
                         "No safe mapping exists, so the original is kept.", True),
    "invalid_currency": ("Missing or unknown currency", "Flagged", "Amounts cannot be converted.", True),
    "missing_value": ("Missing required values", "Flagged", "Values are never invented.", True),
    "invalid_amount": ("Non-numeric or negative revenue/cost", "Flagged",
                       "Left out of financial totals; no replacement value is assumed.", True),
    "zero_amount": ("Zero revenue or cost on an active job", "Flagged", "May be unbilled.", True),
    "cancelled_with_value": ("Cancelled jobs carrying revenue or cost", "Excluded from financials",
                             "A cancelled shipment earns nothing; the values are kept for audit.", True),
    "delivered_no_invoice": ("Delivered jobs without an invoice date", "Flagged",
                             "Possible revenue leakage; the branch must raise or record the invoice.", True),
    "payment_no_invoice": ("Payment recorded without an invoice", "Flagged", "Invoice record missing.", True),
    "negative_gp": ("Negative gross profit", "Preserved and flagged",
                    "Loss-making jobs are real business exceptions until proven otherwise.", False),
    "suspect_amount": ("Suspected keying error (revenue or cost about 10x the other)", "Flagged",
                       "Looks like an extra digit, but the true value is unknown, so it is not altered.", True),
    "foreign_currency": ("Amounts in USD or AED", "Converted",
                         "One configured rate per currency applied to both revenue and cost.", False),
}


@dataclass
class CleaningResult:
    raw: pd.DataFrame
    cleaned: pd.DataFrame
    excluded: pd.DataFrame
    audit: pd.DataFrame
    processed_at: datetime

    def issue_summary(self) -> pd.DataFrame:
        rows = []
        for key, (title, action, reason, to_branch) in ISSUES.items():
            hits = self.audit[self.audit.issue_type == key]
            examples = hits.drop_duplicates("job_no").head(3)
            rows.append({
                "issue_type": key, "issue": title,
                "records": hits.source_row.nunique(),
                "example_jobs": ", ".join(examples.job_no.astype(str)),
                "original_values": " | ".join(examples.original.astype(str)),
                "corrected_values": " | ".join(examples.corrected.astype(str).replace("", "-")),
                "action": action, "reason": reason, "return_to_branch": to_branch,
            })
        return pd.DataFrame(rows).sort_values("records", ascending=False, ignore_index=True)


def normalise_text(value) -> str:
    return "" if value is None or (isinstance(value, float) and pd.isna(value)) else " ".join(str(value).split())


def parse_date(value) -> tuple[date | None, str]:
    """Parse one cell as stored. Returns (date, kind): blank, text, cell or invalid."""
    if value is None or normalise_text(value) == "":
        return None, "blank"
    if isinstance(value, datetime):
        return value.date(), "cell"
    if isinstance(value, date):
        return value, "cell"
    text = normalise_text(value)
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date(), "text"
        except ValueError:
            continue
    return None, "invalid"


def swap_day_month(value: date) -> date | None:
    try:
        return date(value.year, value.day, value.month)
    except ValueError:
        return None


def _data_period(raw: pd.DataFrame, columns: list[str]) -> set[tuple[int, int]]:
    """(year, month) pairs proven by unambiguous text dates (day above 12) in these columns."""
    period = set()
    for column in columns:
        for value in raw[column]:
            parsed, kind = parse_date(value)
            if kind == "text" and parsed.day > 12:
                period.add((parsed.year, parsed.month))
    return period


def _max_invoice_lag(raw: pd.DataFrame) -> int:
    """Longest booking-to-invoice gap among rows where both dates are stored as text."""
    lags = []
    for booking, invoice in zip(raw.booking_date, raw.invoice_date):
        (b, bk), (i, ik) = parse_date(booking), parse_date(invoice)
        if bk == ik == "text" and i >= b:
            lags.append((i - b).days)
    return max(lags, default=31)


def resolve_cell_date(value: date, period: set) -> tuple[date, str | None]:
    """Undo Excel's month-first reading when the swapped date falls in the data period."""
    swapped = swap_day_month(value)
    if swapped and swapped != value and (swapped.year, swapped.month) in period:
        return swapped, "swapped_date"
    return value, None


class _Audit:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, row: int, job: str, issue: str, field: str, original, corrected="") -> None:
        def show(v):
            if isinstance(v, datetime):
                return v.date().isoformat()
            return "" if v is None else str(v)

        self.rows.append({"source_row": row, "job_no": job, "issue_type": issue, "field": field,
                          "original": show(original), "corrected": show(corrected),
                          "action": ISSUES[issue][1], "reason": ISSUES[issue][2]})


def _canonical_names(frame: pd.DataFrame) -> dict[tuple[str, str], str]:
    """Map (branch, variant) to a canonical full name only when exactly one candidate matches."""
    names = frame.salesperson.map(normalise_text)
    counts = names.value_counts()
    proper = [n for n in counts.index
              if n == n.title() and all(len(part) > 1 for part in n.split())]
    branch_names: dict[str, set[str]] = {}
    for branch, name in zip(frame.branch.map(normalise_text).str.title(), names):
        if name in proper:
            branch_names.setdefault(branch, set()).add(name)
    mapping = {}
    for branch, name in set(zip(frame.branch.map(normalise_text).str.title(), names)):
        parts = name.lower().split()
        if not parts:
            continue
        matches = []
        for candidate in branch_names.get(branch, set()):
            cand = candidate.lower().split()
            same = parts == cand
            initial = (len(parts) == len(cand) == 2 and parts[0] == cand[0]
                       and len(parts[1].rstrip(".")) == 1 and cand[1].startswith(parts[1][0]))
            if same or initial:
                matches.append(candidate)
        if len(matches) == 1:
            mapping[(branch, name)] = matches[0]
    return mapping


def clean_shipments(raw: pd.DataFrame) -> CleaningResult:
    raw = raw.copy(deep=True)
    audit = _Audit()
    # Bookings get their own period: invoices and payments run later than bookings do.
    booking_period = _data_period(raw, ["booking_date"])
    period = _data_period(raw, DATE_COLUMNS)
    max_lag = _max_invoice_lag(raw)

    duplicate = raw.duplicated(subset=EXPECTED_COLUMNS, keep="first")
    for _, row in raw[duplicate].iterrows():
        audit.add(row.source_row, row.job_no, "exact_duplicate", "all", "duplicate row")
    unique = raw[~duplicate]
    for _, row in unique[unique.job_no.duplicated(keep=False)].iterrows():
        audit.add(row.source_row, row.job_no, "conflicting_duplicate", "job_no", row.job_no)

    names = _canonical_names(unique)
    zone_counts = (unique.assign(b=unique.branch.map(normalise_text).str.title(),
                                 z=unique.zone.map(normalise_text).str.title())
                   .groupby(["b", "z"]).size())
    branch_zone = {}
    for branch in zone_counts.index.get_level_values(0).unique():
        counts = zone_counts[branch]
        if counts.max() / counts.sum() >= 0.9:
            branch_zone[branch] = counts.idxmax()

    records = []
    for row in unique.to_dict("records"):
        n, job = row["source_row"], normalise_text(row["job_no"]).upper()
        flags: list[str] = []

        def flag(issue, field, original, corrected="", _n=n, _job=job, _flags=flags):
            audit.add(_n, _job, issue, field, original, corrected)
            _flags.append(issue)

        out = {"source_row": n, "job_no": job}
        for column in ["branch", "zone", "salesperson", "customer", "origin", "destination"]:
            text = normalise_text(row[column])
            if column in ("branch", "zone"):
                text = text.title()
            elif column in ("origin", "destination"):
                text = text.upper()
            if not text:
                flag("missing_value", column, row[column])
            elif text != str(row[column]) and column != "salesperson":
                flag("whitespace_case", column, row[column], text)
            out[column] = text

        canonical = names.get((out["branch"], out["salesperson"]), out["salesperson"])
        if canonical != str(row["salesperson"]):
            flag("name_variant", "salesperson", row["salesperson"], canonical)
        out["salesperson"] = canonical

        expected_zone = branch_zone.get(out["branch"])
        if expected_zone and out["zone"] != expected_zone:
            flag("zone_mismatch", "zone", out["zone"], expected_zone)
            out["zone"] = expected_zone

        for column, allowed in [("mode", VALID_MODES), ("direction", VALID_DIRECTIONS),
                                ("status", VALID_STATUSES)]:
            text = normalise_text(row[column])
            value = allowed.get(text.lower())
            if value is None:
                flag("invalid_category", column, row[column])
            elif value != row[column]:
                flag("whitespace_case", column, row[column], value)
            out[column] = value or text

        currency = normalise_text(row["currency"]).upper()
        out["currency"] = currency
        if currency not in ("INR", "USD", "AED"):
            flag("invalid_currency", "currency", row["currency"])
        elif currency != "INR":
            flag("foreign_currency", "currency", currency, "INR (at configured rate)")

        # Dates
        kinds = {}
        for column in DATE_COLUMNS:
            value, kind = parse_date(row[column])
            kinds[column] = kind
            if kind == "invalid":
                flag("invalid_date", column, row[column])
            elif kind == "text":
                flag("text_date", column, row[column], value)
            elif kind == "cell":
                fixed, issue = resolve_cell_date(
                    value, booking_period if column == "booking_date" else period)
                if issue:
                    flag(issue, column, value, fixed)
                value = fixed
            out[column] = value

        stored, _ = parse_date(row["booking_date"])
        if (kinds["booking_date"] == "cell" and out["booking_date"] != stored
                and (stored.year, stored.month) in booking_period):
            invoice = out["invoice_date"]
            if invoice is None:
                flag("ambiguous_date", "booking_date", stored, out["booking_date"])
            elif (not 0 <= (invoice - out["booking_date"]).days <= max_lag
                  and 0 <= (invoice - stored).days <= max_lag):
                flag("date_by_sequence", "booking_date", out["booking_date"], stored)
                out["booking_date"] = stored
        if out["booking_date"] is None:
            flag("missing_value", "booking_date", row["booking_date"])

        if out["booking_date"] and out["invoice_date"] and out["invoice_date"] < out["booking_date"]:
            flag("invoice_before_booking", "invoice_date",
                 f"booked {out['booking_date']}, invoiced {out['invoice_date']}")
        if out["invoice_date"] and out["payment_date"] and out["payment_date"] < out["invoice_date"]:
            flag("payment_before_invoice", "payment_date",
                 f"invoiced {out['invoice_date']}, paid {out['payment_date']}")
        if out["payment_date"] and not out["invoice_date"]:
            flag("payment_no_invoice", "invoice_date", out["payment_date"])

        cancelled = out["status"] == "Cancelled"
        for column in ["revenue", "cost"]:
            amount = pd.to_numeric(re.sub(r"[,\s]", "", normalise_text(row[column])) or None,
                                   errors="coerce")
            if pd.isna(amount) or amount < 0:
                flag("invalid_amount", column, row[column])
                amount = float("nan")
            elif amount == 0 and not cancelled:
                flag("zero_amount", column, row[column])
            out[column] = float(amount)

        revenue, cost = out["revenue"], out["cost"]
        if cancelled:
            if revenue > 0 or cost > 0:
                flag("cancelled_with_value", "revenue/cost", f"{currency} {revenue:,.2f} / {cost:,.2f}")
        else:
            if revenue - cost < 0:
                flag("negative_gp", "revenue/cost", f"{currency} {revenue:,.2f} / {cost:,.2f}")
            if revenue > 0 and cost > 0 and not SUSPECT_RATIO_LOW <= revenue / cost <= SUSPECT_RATIO_HIGH:
                flag("suspect_amount", "revenue/cost", f"{currency} {revenue:,.2f} / {cost:,.2f}")
        if out["status"] == "Delivered" and out["invoice_date"] is None:
            flag("delivered_no_invoice", "invoice_date", "")

        out["issue_flags"] = ", ".join(dict.fromkeys(flags))
        records.append(out)

    cleaned = pd.DataFrame(records)
    for column in DATE_COLUMNS:
        cleaned[column] = pd.to_datetime(cleaned[column])
    columns = ["source_row", "job_no", "issue_type", "field", "original", "corrected", "action", "reason"]
    return CleaningResult(raw=raw, cleaned=cleaned, excluded=raw[duplicate].copy(),
                          audit=pd.DataFrame(audit.rows, columns=columns),
                          processed_at=datetime.now().astimezone())
