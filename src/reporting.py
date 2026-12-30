"""Build the Part B data-quality report as Markdown and safe CSV exports."""
from __future__ import annotations

import pandas as pd

from src.analytics import before_after
from src.currency import RateTable
from src.data_cleaning import CleaningResult


NOT_APPLICABLE = ("Not testable: 'paid jobs without payment dates'. The file has no Paid status; "
                  "a blank payment date is treated as unpaid.")


def money(value) -> str:
    return "Unavailable (rate missing)" if value is None or pd.isna(value) else f"INR {value:,.0f}"


def safe_csv(frame: pd.DataFrame) -> bytes:
    """CSV export that neutralises spreadsheet formula injection in text cells."""
    def clean(v):
        return "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t")) else v

    return frame.apply(lambda col: col.map(clean)).to_csv(index=False).encode("utf-8-sig")


def branch_return_list(result: CleaningResult, summary: pd.DataFrame) -> pd.DataFrame:
    keys = summary[summary.return_to_branch].issue_type
    rows = result.audit[result.audit.issue_type.isin(keys)]
    lookup = result.cleaned.drop_duplicates("job_no").set_index("job_no").branch
    return rows.assign(branch=rows.job_no.map(lookup))[
        ["branch", "job_no", "source_row", "issue_type", "field", "original", "corrected", "reason"]
    ].sort_values(["branch", "issue_type", "job_no"], ignore_index=True)


def markdown_report(result: CleaningResult, table: RateTable) -> str:
    summary = result.issue_summary()
    totals = before_after(result.raw, result.cleaned, table)
    (rev0, gp0), (rev1, gp1) = totals["before"], totals["after"]
    rev_s, gp_s = totals["after_without_suspects"]

    def delta(a, b):
        return None if a is None or b is None else b - a

    lines = [
        "# SAR Group - Data Quality Report", "",
        f"Raw rows: {len(result.raw):,}. Cleaned rows: {len(result.cleaned):,}. "
        f"Excluded rows: {len(result.excluded):,}. Unique job numbers: {result.raw.job_no.nunique():,}.", "",
        "## Exchange rates", "",
        ", ".join(f"1 {c} = INR {r}" for c, r in table.rates.items()) or "No rates configured.",
        f"Effective {table.effective_date}. Source: {table.source}.",
        "" if table.approved_by_sar else "**These are reference rates, not approved by SAR Group.**", "",
        "## Financial impact of cleaning", "",
        "| Measure | Before | After | Change |", "|---|---|---|---|",
        f"| Total revenue | {money(rev0)} | {money(rev1)} | {money(delta(rev0, rev1))} |",
        f"| Total gross profit | {money(gp0)} | {money(gp1)} | {money(delta(gp0, gp1))} |", "",
        "### Bridge", "", "| Step | Revenue | Gross profit |", "|---|---|---|",
        *[f"| {r.step} | {money(r.revenue)} | {money(r.gross_profit)} |"
          for r in totals["bridge"].itertuples()], "",
        f"**Sensitivity:** {totals['suspect_count']} jobs look like keying errors. They are kept in the "
        f"figures above. Without them revenue is {money(rev_s)} and gross profit {money(gp_s)}.", "",
        "## Issues found", "",
    ]
    for r in summary[summary.records > 0].itertuples():
        lines += [f"### {r.issue}", "",
                  f"- Records affected: {r.records}", f"- Action: {r.action}", f"- Reason: {r.reason}",
                  f"- Return to branch: {'Yes' if r.return_to_branch else 'No'}", "",
                  "| Job | Field | Original | Corrected |", "|---|---|---|---|"]
        examples = result.audit[result.audit.issue_type == r.issue_type].head(3)
        lines += [f"| {e.job_no} | {e.field} | {e.original or '(blank)'} | {e.corrected or '-'} |"
                  for e in examples.itertuples()]
        lines.append("")
    lines += ["## Checks that found no records", ""]
    lines += [f"- {r.issue}" for r in summary[summary.records == 0].itertuples()]
    lines += ["", NOT_APPLICABLE]
    return "\n".join(lines) + "\n"
