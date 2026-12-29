"""Navigation."""
import streamlit as st

PAGES = ["Executive Dashboard", "Regional Performance", "Salesperson Performance",
         "Exceptions & Alerts", "Data Quality Report", "Enquiry CRM", "Methodology & Settings"]


def navigation() -> str:
    st.sidebar.markdown("## SAR LOGISTICS\nINTELLIGENCE")
    return st.sidebar.radio("Navigate", PAGES, key="page", label_visibility="collapsed")
