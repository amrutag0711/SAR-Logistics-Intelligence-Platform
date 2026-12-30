"""SAR Logistics Intelligence: run with `streamlit run app.py`."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd
import streamlit as st

from config import DEFAULT_FX, get_setting
from src import analytics
from src.components import filters, sidebar
from src.components.login import require_password
from src.components.ui import apply_style
from src.currency import RateTable, convert_to_inr, default_rates
from src.data_cleaning import CleaningResult, clean_shipments
from src.data_loader import DatasetError, find_dataset, load_raw
from src.exceptions import default_as_of
from src.pages import crm, dashboard, data_quality, exceptions, regional, salesperson, settings

st.set_page_config(page_title="SAR Logistics Intelligence", page_icon="🚢", layout="wide")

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
    apply_style()
    if expected := get_setting("APP_PASSWORD"):
        require_password(expected)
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

    st.session_state.pop("fx_badge", None)
    missing = rates.missing(jobs.currency)
    if missing:
        st.error(f"No exchange rate for {', '.join(missing)}. INR totals that include these currencies "
                 "are not shown. Enter approved rates in Methodology & Settings.")
    elif not rates.approved_by_sar and (jobs.currency != "INR").any():
        st.session_state.fx_badge = (f"Indicative FX, not SAR-approved: USD {rates.rates.get('USD')} · "
                                     f"AED {rates.rates.get('AED')} · "
                                     f"{rates.effective_date or DEFAULT_FX['effective_date']}")

    pages = {"Executive Dashboard": dashboard, "Regional Performance": regional,
             "Salesperson Performance": salesperson, "Exceptions & Alerts": exceptions,
             "Data Quality Report": data_quality, "Methodology & Settings": settings}
    uses_filters = page not in ("Data Quality Report", "Methodology & Settings")
    filtered = filters.render(jobs) if uses_filters else jobs
    pages[page].render(Context(result, jobs, filtered, rates, as_of, name))


main()
