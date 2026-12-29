"""Navigation."""
import streamlit as st

PAGES = ["Executive Dashboard", "Regional Performance", "Salesperson Performance",
         "Exceptions & Alerts", "Data Quality Report", "Enquiry CRM", "Methodology & Settings"]


def navigation() -> str:
    st.sidebar.markdown('<div class="brand"><b>SAR LOGISTICS</b><span>Intelligence</span></div>',
                        unsafe_allow_html=True)
    return st.sidebar.radio("Navigate", PAGES, key="page", label_visibility="collapsed")
