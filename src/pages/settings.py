"""Methodology, exchange-rate configuration and data transparency."""
import streamlit as st

from config import DEFAULT_FX, OVERDUE_DAYS
from src.components import tables, ui
from src.currency import RateTable, default_rates

METHODOLOGY = f"""
**Gross profit** = INR revenue − INR cost. **GP %** = total gross profit ÷ total revenue × 100.
**Jobs** = unique job numbers. **Payment days** = mean of payment date − invoice date, for invoices
with both dates in the right order. **Unpaid** = invoiced more than {OVERDUE_DAYS} days before the as-of date
with no payment by then. The amount shown is job revenue (the file has no invoice amount).

**Exclusions.** Exact duplicate rows are removed. Cancelled jobs are kept but left out of revenue, cost,
profit and job counts. Suspected keying errors and negative-margin jobs stay in, flagged.

**Dates.** Text dates are day/month/year. Excel date cells were read month-first, so they are swapped back
when that lands inside the period proven by the text dates. Month filters use booking date.

**Currency.** One rate per currency, applied to revenue and cost alike. A single rate is used for all
dates, so it is not a transaction-date valuation. If a needed rate is missing, INR totals show as "—".
"""


def render(ctx) -> None:
    ui.header("Methodology & Settings", "Definitions, exchange rates and data lineage", st.session_state.get("fx_badge", ""))
    st.markdown(METHODOLOGY)

    st.subheader("Exchange rates (INR per 1 unit)")
    current = ctx.rates
    st.caption(f"Effective: {current.effective_date} · Source: {current.source}")
    st.markdown(f"[Default reference source]({DEFAULT_FX['source_url']})")
    with st.form("fx"):
        a, b = st.columns(2)
        usd = a.number_input("USD", min_value=0.0001, value=current.rates.get("USD"), format="%.4f")
        aed = b.number_input("AED", min_value=0.0001, value=current.rates.get("AED"), format="%.4f")
        when = st.text_input("Effective date", current.effective_date)
        source = st.text_input("Rate source", current.source)
        approved = st.checkbox("These rates are approved by SAR Group", current.approved_by_sar)
        saved = st.form_submit_button("Apply rates")
    if saved:
        if not source.strip() or not when.strip():
            st.error("Enter both a source and an effective date.")
        else:
            st.session_state.rates = RateTable({"USD": usd, "AED": aed}, when, source, approved)
            st.rerun()
    a, b = st.columns(2)
    if a.button("Restore reference rates"):
        st.session_state.rates = default_rates()
        st.rerun()
    if b.button("Clear rates (show no converted totals)"):
        st.session_state.rates = RateTable({}, "", "Not configured", False)
        st.rerun()
    st.caption("Changes apply to your browser session only. Set permanent values in Streamlit secrets "
               "(FX_USD, FX_AED, FX_DATE, FX_SOURCE, FX_APPROVED).")

    st.subheader("Ageing as-of date")
    value = st.date_input("Measure unpaid age up to", ctx.as_of, format="DD/MM/YYYY")
    if value != ctx.as_of:
        st.session_state.as_of = value
        st.rerun()

    st.subheader("Data transparency")
    result = ctx.result
    st.markdown(f"""
| Item | Value |
|---|---|
| Dataset file | {ctx.dataset_name} |
| Raw records | {len(result.raw):,} |
| Unique job references | {result.raw.job_no.nunique():,} |
| Cleaned records | {len(result.cleaned):,} |
| Excluded records | {len(result.excluded):,} |
| Last processed | {result.processed_at:%d %b %Y %H:%M:%S %Z} |
""")
    st.markdown("**Excluded rows**")
    tables.show(result.excluded[["source_row", "job_no", "branch", "customer", "revenue", "currency"]]
                .astype({"revenue": float}), height=240)
