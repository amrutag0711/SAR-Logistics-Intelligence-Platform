"""Plotly chart builders with one consistent palette."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Mid tones that read well on both light and dark backgrounds.
NAVY, TEAL, GREEN, RED, AMBER = "#3a6fd8", "#97b7f0", "#1f9d63", "#d9534a", "#dd9a12"
STATUS_COLOURS = {"Delivered": GREEN, "In transit": TEAL, "Booked": AMBER, "Cancelled": RED}


def crore(frame, *columns):
    """Indian readers think in crore, not millions."""
    return frame.assign(**{c: frame[c] / 1e7 for c in columns})


def month_names(values):
    """'2026-09' reads as 'Sep 2026'; anything else is left alone."""
    parsed = pd.to_datetime(values, format="%Y-%m", errors="coerce")
    return [value if pd.isna(date) else date.strftime("%b %Y") for value, date in zip(values, parsed)]


def show(fig, height: int = 340) -> None:
    clear = "rgba(0,0,0,0)"
    fig.update_layout(paper_bgcolor=clear, plot_bgcolor=clear, title_font=dict(size=14))
    fig.update_layout(height=height, margin=dict(l=16, r=24, t=48, b=16), legend_title_text="",
                      legend=dict(orientation="h", y=-0.2), hovermode="closest")
    st.plotly_chart(fig, width="stretch")


def bars(frame, x, y, title, colour=NAVY, horizontal=False, ylabel="INR"):
    if x == "month":
        frame = frame.assign(month=month_names(frame.month))
    if ylabel == "INR" or y in ("revenue", "gross_profit", "cost"):
        frame, ylabel = crore(frame, y), "₹ crore"
    if horizontal:
        fig = px.bar(frame, x=y, y=x, orientation="h", title=title, labels={y: ylabel, x: ""})
        fig.update_yaxes(autorange="reversed", type="category")
    else:
        fig = px.bar(frame, x=x, y=y, title=title, labels={y: ylabel, x: ""})
        fig.update_xaxes(type="category")
    fig.update_traces(marker_color=colour,
                      hovertemplate="%{y}: %{x:,.2f}<extra></extra>" if horizontal
                      else "%{x}: %{y:,.2f}<extra></extra>")
    return fig


def revenue_cost(frame, x, title):
    if x == "month":
        frame = frame.assign(month=month_names(frame.month))
    frame = crore(frame, "revenue", "cost")
    fig = go.Figure([go.Bar(name="Revenue", x=frame[x], y=frame.revenue, marker_color=NAVY),
                     go.Bar(name="Cost", x=frame[x], y=frame.cost, marker_color=TEAL)])
    fig.update_layout(title=title, barmode="group", yaxis_title="₹ crore")
    fig.update_traces(hovertemplate="%{x}: ₹%{y:,.2f} Cr")
    fig.update_xaxes(type="category")
    return fig


def profit_line(frame, x, title):
    if x == "month":
        frame = frame.assign(month=month_names(frame.month))
    frame = crore(frame, "gross_profit")
    colours = [GREEN if v >= 0 else RED for v in frame.gross_profit]
    fig = go.Figure(go.Scatter(x=frame[x], y=frame.gross_profit, mode="lines+markers",
                               line=dict(color=NAVY), marker=dict(color=colours, size=10)))
    fig.update_layout(title=title, yaxis_title="₹ crore")
    fig.update_traces(hovertemplate="%{x}: ₹%{y:,.2f} Cr<extra></extra>")
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(type="category")
    return fig


def status_bars(counts, title):
    total = counts.jobs.sum()
    labels = [f"{jobs:,} ({jobs / total:.0%})" for jobs in counts.jobs]
    fig = go.Figure(go.Bar(x=counts.jobs, y=counts.status, orientation="h", text=labels,
                           textposition="outside", cliponaxis=False,
                           marker_color=[STATUS_COLOURS.get(v, NAVY) for v in counts.status],
                           hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_layout(title=title)
    fig.update_xaxes(visible=False, range=[0, counts.jobs.max() * 1.25])
    fig.update_yaxes(autorange="reversed", type="category")
    return fig
