"""Global sidebar filters shared by all analytics pages."""
import streamlit as st

from src.analytics import MULTI_FILTERS, apply_filters

LABELS = {"month": "Month (booking)", "zone": "Zone", "branch": "Branch", "salesperson": "Salesperson",
          "mode": "Mode", "direction": "Direction", "status": "Job status", "customer": "Customer"}
KEYS = [f"f_{k}" for k in MULTI_FILTERS] + ["f_dates", "f_min", "f_max", "f_suspect"]


def keep_state() -> None:
    """Stop Streamlit discarding filter values on pages that do not draw the widgets."""
    for key in KEYS:
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]


def _reset() -> None:
    for key in KEYS:
        st.session_state.pop(key, None)


def render(frame):
    box = st.sidebar
    box.markdown("### Filters")
    selected = {}
    for key in MULTI_FILTERS[:6]:
        selected[key] = box.multiselect(LABELS[key], sorted(frame[key].dropna().unique()),
                                        key=f"f_{key}", placeholder="All")
    with box.expander("Advanced filters"):
        for key in MULTI_FILTERS[6:]:
            selected[key] = st.multiselect(LABELS[key], sorted(frame[key].dropna().unique()),
                                           key=f"f_{key}", placeholder="All")
        dates = st.date_input("Booking date range", value=(), key="f_dates", format="DD/MM/YYYY")
        if len(dates) >= 1:
            selected["date_from"] = dates[0]
        if len(dates) == 2:
            selected["date_to"] = dates[1]
        rates_ok = frame.fx_rate.notna().all()
        selected["min_revenue"] = st.number_input("Minimum revenue (INR)", min_value=0.0, value=None,
                                                  step=10000.0, key="f_min", disabled=not rates_ok)
        selected["max_revenue"] = st.number_input("Maximum revenue (INR)", min_value=0.0, value=None,
                                                  step=10000.0, key="f_max", disabled=not rates_ok)
        selected["exclude_suspect"] = st.checkbox("Exclude suspected keying errors", key="f_suspect")
    box.button("Reset filters", on_click=_reset, width="stretch")
    result = apply_filters(frame, selected)
    box.caption(f"{len(result):,} of {len(frame):,} cleaned records selected")
    return result
