"""Exceptions and alerts."""
import pandas as pd
import streamlit as st

from src import exceptions
from src.components import tables, ui


def render(ctx) -> None:
    ui.header("Exceptions & Alerts", "Jobs that need attention", st.session_state.get("fx_badge", ""))
    st.caption(f"Ageing is measured as of {ctx.as_of:%d %b %Y} (change it in Methodology & Settings). "
               "All sidebar filters apply.")
    found = exceptions.all_exceptions(ctx.filtered, ctx.as_of)
    columns = st.columns(3)
    for i, (name, table) in enumerate(found.items()):
        columns[i % 3].metric(name, f"{len(table):,}")
    for tab, (name, table) in zip(st.tabs(list(found)), found.items()):
        with tab:
            if name == "Unpaid over 60 days" and len(table):
                st.markdown(f"**Exposure:** ₹{table.amount_inr.sum(min_count=1):,.0f} (job revenue)")
            if name == "Negative gross profit":
                st.caption("Amount column shows gross profit, not revenue.")
            tables.show(table, height=420)
            tables.download(f"Download {name.lower()} (CSV)", table,
                            f"{name.lower().replace(' ', '_')}.csv", f"dl_ex_{name}")
    combined = pd.concat([t.assign(category=n) for n, t in found.items()], ignore_index=True)
    tables.download("Download all exceptions (CSV)", combined, "all_exceptions.csv", "dl_all")
