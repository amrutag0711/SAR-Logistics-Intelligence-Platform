"""Zone and branch performance."""
import streamlit as st

from src import analytics
from src.components import charts, kpi_cards, tables, ui

ORDER = ["rank", "revenue", "gross_profit", "gp_percent", "jobs", "negative_jobs"]


def render(ctx) -> None:
    frame = ctx.filtered
    ui.header("Regional Performance", "Zones and branches compared", st.session_state.get("fx_badge", ""))
    kpi_cards.render(analytics.kpis(frame))
    zones = analytics.group_performance(frame, "zone")
    if zones.empty:
        st.info("No records match the current filters.")
        return
    st.subheader("Zone comparison")
    tables.show(zones[["zone"] + ORDER])
    a, b = st.columns(2)
    with a:
        charts.show(charts.revenue_cost(zones, "zone", "Revenue and cost"))
    with b:
        charts.show(charts.bars(zones, "zone", "gp_percent", "GP % by zone", charts.GREEN, ylabel="GP %"))

    st.subheader("Branch comparison within zones")
    branches = analytics.group_performance(frame, ["zone", "branch"])
    metric = st.selectbox("Rank branches by", ["revenue", "gross_profit", "gp_percent", "jobs"],
                          format_func=lambda m: m.replace("_", " ").title())
    branches = branches.sort_values(metric, ascending=False, ignore_index=True)
    branches["rank"] = range(1, len(branches) + 1)
    charts.show(charts.bars(branches, "branch", metric, f"Branches by {metric.replace('_', ' ')}",
                            ylabel=metric.replace("_", " ")))
    for zone in zones.zone:
        st.markdown(f"**{zone}**")
        tables.show(branches[branches.zone == zone][["branch"] + ORDER])
    tables.download("Download branch performance report (CSV)", branches, "branch_performance.csv", "dl_br")
