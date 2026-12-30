"""Salesperson leaderboard and individual detail."""
import streamlit as st

from src import analytics, highlights
from src.components import charts, kpi_cards, tables, ui


def render(ctx) -> None:
    frame = ctx.filtered
    ui.header("Salesperson Performance", "Ranking by revenue and gross profit", st.session_state.get("fx_badge", ""))
    board = analytics.group_performance(frame, "salesperson")
    if board.empty:
        st.info("No records match the current filters.")
        return
    for note in highlights.leader_changes(frame):
        st.warning(f"**Check before quoting:** {note}")
    board["gp_rank"] = board.gross_profit.rank(ascending=False, method="min")
    board = board.rename(columns={"rank": "revenue_rank"})
    a, b = st.columns(2)
    with a:
        charts.show(charts.bars(board.head(15), "salesperson", "revenue", "Top 15 by revenue",
                                horizontal=True), 480)
    with b:
        by_gp = board.sort_values("gross_profit", ascending=False).head(15)
        charts.show(charts.bars(by_gp, "salesperson", "gross_profit", "Top 15 by gross profit",
                                charts.GREEN, horizontal=True), 480)
    st.subheader("Leaderboard")
    shown = board[["salesperson", "revenue_rank", "gp_rank", "revenue", "gross_profit",
                   "gp_percent", "jobs", "negative_jobs"]]
    tables.show(shown)
    tables.download("Download leaderboard (CSV)", shown, "salesperson_leaderboard.csv", "dl_sp")

    st.subheader("Individual detail")
    name = st.selectbox("Salesperson", board.salesperson)
    mine = frame[frame.salesperson == name]
    kpi_cards.render(analytics.kpis(mine))
    months = analytics.group_performance(mine, "month").sort_values("month")
    charts.show(charts.revenue_cost(months, "month", f"{name}: monthly revenue and cost"))
    tables.show(mine[["job_no", "booking_date", "branch", "customer", "mode", "direction", "status",
                      "revenue_inr", "cost_inr", "gp_inr"]], height=360)
