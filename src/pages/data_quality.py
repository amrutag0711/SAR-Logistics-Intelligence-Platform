"""Part B report. Always computed on the whole dataset, not the dashboard filters."""
import io

import streamlit as st

from src import analytics, exceptions, reporting
from src.components import tables, ui


@st.cache_data(show_spinner=False)
def _excel(cleaned, audit, excluded) -> bytes:
    buffer = io.BytesIO()
    with __import__("pandas").ExcelWriter(buffer, engine="openpyxl") as writer:
        cleaned.to_excel(writer, sheet_name="cleaned", index=False)
        audit.to_excel(writer, sheet_name="audit_trail", index=False)
        excluded.astype(str).to_excel(writer, sheet_name="excluded", index=False)
        for sheet in writer.book.worksheets:
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.data_type == "f":  # text beginning '=' must not run as a formula
                        cell.data_type = "s"
    return buffer.getvalue()


def render(ctx) -> None:
    result = ctx.result
    ui.header("Data Quality Report", "Full dataset; dashboard filters do not apply", st.session_state.get("fx_badge", ""))
    a, b, c, d = st.columns(4)
    a.metric("Raw records", f"{len(result.raw):,}")
    b.metric("Unique job numbers", f"{result.raw.job_no.nunique():,}")
    c.metric("Cleaned records", f"{len(result.cleaned):,}")
    d.metric("Excluded records", f"{len(result.excluded):,}")
    st.caption(f"Dataset: {ctx.dataset_name} · processed {result.processed_at:%d %b %Y %H:%M %Z}")

    totals = analytics.before_after(result.raw, result.cleaned, ctx.rates)
    st.subheader("Financial impact of cleaning")
    (rev0, gp0), (rev1, gp1) = totals["before"], totals["after"]
    for label, before, after in (("Revenue", rev0, rev1), ("Gross profit", gp0, gp1)):
        left, right = st.columns(2)
        left.metric(f"{label} before cleaning", reporting.money(before))
        right.metric(f"{label} after cleaning", reporting.money(after))
    tables.show(totals["bridge"])
    rev_s, gp_s = totals["after_without_suspects"]
    st.warning(f"{totals['suspect_count']} jobs look like keying errors and remain in the totals. "
               f"Without them: revenue {reporting.money(rev_s)}, gross profit {reporting.money(gp_s)}.")
    st.markdown("**Totals by original currency (no conversion)**")
    st.dataframe(totals["native"], hide_index=True, width="stretch", column_config={
        "currency": "Currency",
        **{key: st.column_config.NumberColumn(label, format="%,.0f") for key, label in (
            ("raw_revenue", "Revenue before"), ("raw_gross_profit", "Gross profit before"),
            ("clean_revenue", "Revenue after"), ("clean_gross_profit", "Gross profit after"))}})

    summary = result.issue_summary()
    st.subheader("Issues found")
    found = summary[summary.records > 0]
    tables.show(found[["issue", "records", "action", "reason", "return_to_branch", "example_jobs"]])
    for row in found.itertuples():
        with st.expander(f"{row.issue} — {row.records} records · {row.action}"):
            st.write(row.reason)
            hits = result.audit[result.audit.issue_type == row.issue_type]
            tables.show(hits[["job_no", "source_row", "field", "original", "corrected"]], height=260)
    st.subheader("Checks that found nothing")
    st.markdown("\n".join(f"- {t}" for t in summary[summary.records == 0].issue))

    st.caption(reporting.NOT_APPLICABLE)

    st.subheader("Return to branches for correction")
    back = reporting.branch_return_list(result, summary)
    tables.show(back.groupby(["branch", "issue_type"]).size().unstack(fill_value=0).reset_index())

    st.subheader("Reconciliation checks (full dataset)")
    checks = analytics.reconcile(ctx.all_jobs)
    if checks.reconciles.isna().any():
        st.warning("Financial checks cannot run until all exchange rates are configured.")
    elif checks.reconciles.all():
        st.success(f"All {len(checks)} checks pass: grouped totals equal row-level totals.")
    else:
        st.error("Some totals do not reconcile.")
        tables.show(checks[~checks.reconciles.astype(bool)])
    rows_ok = len(result.cleaned) + len(result.excluded) == len(result.raw)
    (st.success if rows_ok else st.error)("Row count check: cleaned + excluded = raw.")

    st.subheader("Downloads")
    everything = exceptions.all_exceptions(ctx.all_jobs, ctx.as_of)
    import pandas as pd

    combined = pd.concat([t.assign(category=n) for n, t in everything.items()], ignore_index=True)
    a, b, c = st.columns(3)
    with a:
        tables.download("Exception report (CSV)", combined, "exception_report.csv", "dq_ex")
        tables.download("Audit trail (CSV)", result.audit, "audit_trail.csv", "dq_audit")
    with b:
        tables.download("Branch correction list (CSV)", back, "branch_corrections.csv", "dq_back")
        st.download_button("Full report (Markdown)", reporting.markdown_report(result, ctx.rates),
                           "data_quality_report.md", "text/markdown")
    with c:
        st.download_button("Cleaned dataset (Excel)",
                           _excel(result.cleaned, result.audit, result.excluded),
                           "sar_cleaned_dataset.xlsx")
