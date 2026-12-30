"""Navigation."""
import streamlit as st

PAGES = ["Executive Dashboard", "Regional Performance", "Salesperson Performance",
         "Exceptions & Alerts", "Data Quality Report", "Enquiry CRM", "Methodology & Settings"]
ICONS = ["dashboard", "map", "groups", "notification_important", "fact_check", "contact_page", "settings"]


def navigation() -> str:
    st.sidebar.markdown('<div class="brand"><div class="mark">SL</div><div><b>SAR Logistics</b>'
                        '<span>Intelligence platform</span></div></div>', unsafe_allow_html=True)
    return st.sidebar.radio("Navigate", PAGES, key="page", label_visibility="collapsed",
                            format_func=lambda p: f":material/{ICONS[PAGES.index(p)]}: {p}")
