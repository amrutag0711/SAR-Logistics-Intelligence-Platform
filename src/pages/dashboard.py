"""Executive Dashboard."""
import streamlit as st

from src import analytics, exceptions, highlights
from src.components import charts, kpi_cards, tables


def render(ctx) -> None:
    frame = ctx.filtered
    st.title("Executive Dashboard")
    kpi_cards.render(analytics.kpis(frame))
    if frame.empty:
        st.info("No records match the current filters.")
        return

    st.subheader("Needs attention")
    cards = "".join(
        f'<div class="attn {"amber" if i else ""}"><div class="kpi-label">{item["title"]}</div>'
        f'<div class="kpi-value">{item["count"]:,}</div>'
        f'<div class="kpi-note">{kpi_cards.inr(item["value"])} {item["meaning"]}</div></div>'
        for i, item in enumerate(highlights.needs_attention(frame, ctx.as_of)))
    st.markdown(f'<div class="attn-row">{cards}</div>', unsafe_allow_html=True)
    st.caption("Job lists are on the Exceptions & Alerts page.")

    suspects = int(analytics.active(frame).issue_flags.str.contains(analytics.SUSPECT).sum())
    if suspects:
        lines = [f"**Check before quoting:** totals include {suspects} suspected keying errors "
                 "(revenue or cost about 10× the other). Use Advanced filters to exclude them."]
        lines += [f"- {note}" for note in highlights.leader_changes(frame)]
        st.warning("\n".join(lines))

    overdue = exceptions.overdue_unpaid(frame, ctx.as_of)
    notes = analytics.insights(frame, overdue)
    if notes:
        with st.expander("Executive insights (calculated from the filtered data)", expanded=True):
            st.markdown("\n".join(f"- {n}" for n in notes))

    months = analytics.group_performance(frame, "month").sort_values("month")
    zones = analytics.group_performance(frame, "zone")
    a, b = st.columns(2)
    with a:
        charts.show(charts.bars(months, "month", "revenue", "Revenue by booking month"))
    with b:
        charts.show(charts.profit_line(months, "month", "Gross profit trend"))
    a, b = st.columns(2)
    with a:
        charts.show(charts.bars(zones, "zone", "revenue", "Revenue by zone"))
    with b:
        charts.show(charts.revenue_cost(zones, "zone", "Revenue vs cost by zone"))
    a, b = st.columns(2)
    with a:
        counts = frame.groupby("status").job_no.nunique().rename("jobs").reset_index()
        charts.show(charts.status_donut(counts, "Jobs by status (includes cancelled)"))
    with b:
        top = analytics.group_performance(frame, "branch").head(8)
        charts.show(charts.bars(top, "branch", "revenue", "Top branches by revenue", horizontal=True))

    st.subheader("Recent exceptions")
    found = exceptions.all_exceptions(frame, ctx.as_of)
    recent = [t.assign(type=name) for name, t in found.items()
              if name != "Other data-quality exceptions" and len(t)]
    if recent:
        import pandas as pd

        table = pd.concat(recent).sort_values("relevant_date", ascending=False).head(10)
        tables.show(table[["type"] + exceptions.COLUMNS])
    else:
        st.success("No exceptions for the current filters.")
    tables.download("Download filtered shipments (CSV)", frame, "shipments_filtered.csv", "dl_ship")
