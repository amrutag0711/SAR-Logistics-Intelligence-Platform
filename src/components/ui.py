"""Shared look of the application, following the active light or dark theme."""
import streamlit as st

TOKENS = {
    "light": {"card": "#ffffff", "line": "#e1e6ef", "text": "#1c2536", "muted": "#66718a",
              "good": "#147a4a", "bad": "#c0362c", "warn": "#b97d00", "shadow": "rgba(16,30,60,.06)"},
    "dark": {"card": "#151d2e", "line": "#27324a", "text": "#e4e9f2", "muted": "#93a0b8",
             "good": "#43c487", "bad": "#f0766b", "warn": "#e9ae3c", "shadow": "rgba(0,0,0,.35)"},
}

CSS = """
.block-container{padding-top:3.2rem;padding-bottom:3rem;max-width:1380px}
[data-testid="stAppDeployButton"],footer{display:none}
[data-testid="stHeader"]{background:transparent}
h1,h2,h3{letter-spacing:-.015em}
h2,h3{font-size:1.02rem!important;font-weight:600!important}
.page-head{border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:18px;
  display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap}
.page-head .t{font-size:1.5rem;font-weight:700;color:var(--text);letter-spacing:-.02em}
.page-head .s{font-size:.86rem;color:var(--muted);margin-top:2px}
.badge{font-size:.74rem;color:var(--warn);border:1px solid var(--line);background:var(--card);
  border-radius:20px;padding:4px 12px}
.kpi-row,.attn-row{display:grid;gap:14px;margin:0 0 18px}
.kpi-row{grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
.attn-row{grid-template-columns:repeat(auto-fit,minmax(240px,1fr));margin-bottom:8px}
.kpi,.attn,[data-testid="stMetric"]{background:var(--card);border:1px solid var(--line);border-radius:10px;
  padding:16px 18px;box-shadow:0 1px 2px var(--shadow)}
.kpi-label{font-size:.8rem;font-weight:500;color:var(--muted)}
.kpi-value{font-size:1.7rem;font-weight:700;color:var(--text);letter-spacing:-.025em;margin:6px 0 2px;
  font-variant-numeric:tabular-nums}
.kpi-value.good{color:var(--good)}.kpi-value.bad{color:var(--bad)}
.kpi-note{font-size:.75rem;color:var(--muted)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px;background:var(--bad)}
.dot.warn{background:var(--warn)}
[data-testid="stPlotlyChart"]{background:var(--card);border:1px solid var(--line);border-radius:10px;
  overflow:hidden;box-shadow:0 1px 2px var(--shadow)}
[data-testid="stForm"],[data-testid="stExpander"] details{background:var(--card);border-radius:10px}
[data-testid="stSidebar"] [data-testid="stExpander"] details{background:transparent;border-color:#2b3b5a}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{font-size:1.6rem!important;font-weight:700;letter-spacing:-.025em;
  font-variant-numeric:tabular-nums}
[data-testid="stMetricLabel"] p{font-size:.8rem;font-weight:500;color:var(--muted)}
[data-testid="stAlertContainer"]{background:var(--card)!important;border:1px solid var(--line);
  border-left:3px solid var(--warn);border-radius:8px;padding:12px 16px}
[data-testid="stAlertContainer"] p,[data-testid="stAlertContainer"] strong{color:var(--text)!important;font-size:.86rem}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]){border-left-color:var(--good)}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]){border-left-color:var(--bad)}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]){border-left-color:#3a6fd8}
.brand{display:flex;gap:12px;align-items:center;padding:0 2px 16px;border-bottom:1px solid #2b3b5a}
.mark{width:38px;height:38px;border-radius:9px;background:#3a6fd8;color:#fff;font-weight:700;
  display:flex;align-items:center;justify-content:center}
.brand b{display:block;color:#fff;font-size:.95rem}.brand span{color:#8fa1c2;font-size:.74rem}
[data-testid="stSidebar"] .stElementContainer:has([data-testid="stRadio"]){width:100%!important}
[data-testid="stSidebar"] [data-testid="stRadio"],[data-testid="stSidebar"] [role="radiogroup"],
[data-testid="stSidebar"] [role="radiogroup"]>div,[data-testid="stRadioOption"]{width:100%}
[data-testid="stSidebar"] [role="radiogroup"]{gap:2px}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{padding:8px 12px;border-radius:7px;margin:0}
[data-testid="stSidebar"] [data-testid="stRadioOption"]>div>div:first-child:not([data-testid="stMarkdownContainer"]){display:none}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:#1a2842}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{background:#2b55a8}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{color:#fff;font-weight:600}
"""


def theme() -> str:
    return "dark" if st.context.theme.type == "dark" else "light"


def apply_style() -> None:
    variables = "".join(f"--{k}:{v};" for k, v in TOKENS[theme()].items())
    st.markdown(f"<style>:root{{{variables}}}{CSS}</style>", unsafe_allow_html=True)


def header(title: str, subtitle: str, badge: str = "") -> None:
    tag = f'<div class="badge">{badge}</div>' if badge else ""
    st.markdown(f'<div class="page-head"><div><div class="t">{title}</div>'
                f'<div class="s">{subtitle}</div></div>{tag}</div>', unsafe_allow_html=True)
