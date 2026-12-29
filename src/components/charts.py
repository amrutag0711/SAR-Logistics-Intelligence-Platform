"""Plotly chart builders with one consistent palette."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

NAVY, TEAL, GREEN, RED, AMBER = "#14315c", "#5b8bd0", "#1a7f4e", "#c0392b", "#d98e04"
STATUS_COLOURS = {"Delivered": GREEN, "In transit": TEAL, "Booked": AMBER, "Cancelled": RED}


def show(fig, height: int = 340) -> None:
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=44, b=8), legend_title_text="",
                      legend=dict(orientation="h", y=-0.2), hovermode="closest")
    st.plotly_chart(fig, width="stretch")


def bars(frame, x, y, title, colour=NAVY, horizontal=False, ylabel="INR"):
    if horizontal:
        fig = px.bar(frame, x=y, y=x, orientation="h", title=title, labels={y: ylabel, x: ""})
        fig.update_yaxes(autorange="reversed", type="category")
    else:
        fig = px.bar(frame, x=x, y=y, title=title, labels={y: ylabel, x: ""})
        fig.update_xaxes(type="category")
    fig.update_traces(marker_color=colour)
    return fig


def revenue_cost(frame, x, title):
    fig = go.Figure([go.Bar(name="Revenue", x=frame[x], y=frame.revenue, marker_color=NAVY),
                     go.Bar(name="Cost", x=frame[x], y=frame.cost, marker_color=TEAL)])
    fig.update_layout(title=title, barmode="group", yaxis_title="INR")
    fig.update_xaxes(type="category")
    return fig


def profit_line(frame, x, title):
    colours = [GREEN if v >= 0 else RED for v in frame.gross_profit]
    fig = go.Figure(go.Scatter(x=frame[x], y=frame.gross_profit, mode="lines+markers",
                               line=dict(color=NAVY), marker=dict(color=colours, size=10)))
    fig.update_layout(title=title, yaxis_title="INR")
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(type="category")
    return fig


def status_donut(counts, title):
    fig = px.pie(counts, names="status", values="jobs", hole=0.55, title=title,
                 color="status", color_discrete_map=STATUS_COLOURS)
    fig.update_traces(textinfo="value+percent")
    return fig
