"""SAR Logistics Intelligence: run with `streamlit run app.py`."""
from __future__ import annotations

import hmac
from dataclasses import dataclass
from datetime import date

import pandas as pd
import streamlit as st

from config import DEFAULT_FX, get_setting
from src import analytics
from src.components import filters, sidebar
from src.currency import RateTable, convert_to_inr, default_rates
from src.data_cleaning import CleaningResult, clean_shipments
from src.data_loader import DatasetError, find_dataset, load_raw
from src.exceptions import default_as_of
from src.pages import crm, dashboard, data_quality, exceptions, regional, salesperson, settings

st.set_page_config(page_title="SAR Logistics Intelligence", page_icon="🚢", layout="wide")

CSS = """<style>
.block-container{padding-top:2.6rem;padding-bottom:3rem;max-width:1360px}
[data-testid="stMainMenu"],[data-testid="stAppDeployButton"],footer{display:none}
h1{font-size:1.85rem!important;color:#14315c;letter-spacing:-.01em;padding-bottom:.3rem!important}
h2,h3{font-size:1.12rem!important;color:#14315c}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid #dde3ee}
.brand{background:linear-gradient(135deg,#14315c,#1f4a86);color:#fff;border-radius:10px;padding:14px 16px;margin-bottom:6px}
.brand b{display:block;font-size:1.05rem;letter-spacing:.06em}
.brand span{font-size:.72rem;opacity:.8;letter-spacing:.14em;text-transform:uppercase}
[data-testid="stSidebar"] [data-testid="stRadio"],[data-testid="stSidebar"] [role="radiogroup"]{width:100%;gap:2px}
[data-testid="stSidebar"] [role="radiogroup"]>div,[data-testid="stRadioOption"]{width:100%}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{padding:7px 12px;border-radius:7px;margin:0}
[data-testid="stSidebar"] [data-testid="stRadioOption"]>div>div:first-child:not([data-testid="stMarkdownContainer"]){display:none}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:#eef2f9}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{background:#14315c}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{color:#fff;font-weight:600}
[data-testid="stSidebar"] .stElementContainer:has([data-testid="stRadio"]){width:100%!important}
.ribbon{font-size:.78rem;color:#7a5200;background:#fff6e0;border:1px solid #f1ddab;border-radius:7px;padding:6px 12px;margin-bottom:10px}
.kpi-row,.attn-row{display:grid;gap:12px;margin:4px 0 18px}
.kpi-row{grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
.attn-row{grid-template-columns:repeat(auto-fit,minmax(240px,1fr));margin-bottom:6px}
.kpi,.attn{background:#fff;border:1px solid #dde3ee;border-radius:10px;padding:14px 16px;box-shadow:0 1px 3px rgba(20,49,92,.07)}
.kpi{border-top:3px solid #14315c}
.attn{border-left:4px solid #c0392b}.attn.amber{border-left-color:#d98e04}
.kpi-label{font-size:.74rem;color:#5a6783;text-transform:uppercase;letter-spacing:.04em}
.kpi-value{font-size:1.65rem;font-weight:700;color:#14315c;margin:3px 0}
.kpi-value.good{color:#1a7f4e}.kpi-value.bad{color:#c0392b}
.kpi-note{font-size:.76rem;color:#6b768f}
[data-testid="stPlotlyChart"],[data-testid="stForm"]{background:#fff;border:1px solid #dde3ee;border-radius:10px}
[data-testid="stPlotlyChart"]{overflow:hidden;box-shadow:0 1px 3px rgba(20,49,92,.07)}
.login-head{text-align:center;margin:8vh 0 14px}
.login-head b{display:block;font-size:1.5rem;color:#14315c;letter-spacing:.05em}
.login-head span{color:#6b768f;font-size:.9rem}
</style>"""


@dataclass
class Context:
    result: CleaningResult
    all_jobs: pd.DataFrame
    filtered: pd.DataFrame
    rates: RateTable
    as_of: date
    dataset_name: str


@st.cache_data(show_spinner="Loading and cleaning the dataset…")
def process(source, mtime: float | None = None) -> CleaningResult:
    return clean_shipments(load_raw(source))


def configured_rates() -> RateTable:
    usd, aed = get_setting("FX_USD"), get_setting("FX_AED")
    if not (usd or aed):
        return default_rates()
    rates = {code: float(v) for code, v in (("USD", usd), ("AED", aed)) if v}
    return RateTable(rates, get_setting("FX_DATE", "not stated"), get_setting("FX_SOURCE", "not stated"),
                     str(get_setting("FX_APPROVED", "false")).lower() == "true")


def password_gate() -> None:
    expected = get_setting("APP_PASSWORD")
    if not expected or st.session_state.get("unlocked"):
        return
    _, middle, _ = st.columns([1, 1.2, 1])
    with middle:
        st.markdown('<div class="login-head"><b>SAR LOGISTICS INTELLIGENCE</b>'
                    '<span>Sales, operations and enquiry tracking</span></div>', unsafe_allow_html=True)
        with st.form("gate"):
            entered = st.text_input("Access password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
        if submitted:
            if hmac.compare_digest(entered.encode(), expected.encode()):
                st.session_state.unlocked = True
                st.rerun()
            st.error("Incorrect password.")
    st.stop()


def load_dataset() -> tuple[CleaningResult, str]:
    path = find_dataset()
    if path is not None:
        return process(path, path.stat().st_mtime), path.name
    upload = st.sidebar.file_uploader("Upload shipment dataset", type="xlsx")
    if upload is None and "upload" not in st.session_state:
        st.title("SAR Logistics Intelligence")
        st.info("No dataset found. Upload the assignment Excel file in the sidebar, place it in data/, "
                "or set SAR_DATA_PATH.")
        st.stop()
    if upload is not None:
        st.session_state.upload = (upload.getvalue(), upload.name)
    content, name = st.session_state.upload
    return process(content), name


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    password_gate()
    filters.keep_state()
    page = sidebar.navigation()
    if page == "Enquiry CRM":
        crm.render(None)  # the CRM works even if the dataset is unavailable
        return
    try:
        result, name = load_dataset()
        rates = st.session_state.get("rates") or configured_rates()
    except (DatasetError, ValueError) as exc:
        st.error(f"Configuration problem: {exc}")
        st.stop()
    jobs = analytics.add_month(convert_to_inr(result.cleaned, rates))
    as_of = st.session_state.get("as_of") or default_as_of(result.cleaned)

    missing = rates.missing(jobs.currency)
    if missing:
        st.error(f"No exchange rate for {', '.join(missing)}. INR totals that include these currencies "
                 "are not shown. Enter approved rates in Methodology & Settings.")
    elif not rates.approved_by_sar and (jobs.currency != "INR").any():
        st.markdown(f'<div class="ribbon">USD and AED converted at reference rates <b>not approved by SAR</b> '
                    f'(USD {rates.rates.get("USD")}, AED {rates.rates.get("AED")}, '
                    f'{rates.effective_date or DEFAULT_FX["effective_date"]}).</div>', unsafe_allow_html=True)

    pages = {"Executive Dashboard": dashboard, "Regional Performance": regional,
             "Salesperson Performance": salesperson, "Exceptions & Alerts": exceptions,
             "Data Quality Report": data_quality, "Methodology & Settings": settings}
    uses_filters = page not in ("Data Quality Report", "Methodology & Settings")
    filtered = filters.render(jobs) if uses_filters else jobs
    pages[page].render(Context(result, jobs, filtered, rates, as_of, name))


main()
