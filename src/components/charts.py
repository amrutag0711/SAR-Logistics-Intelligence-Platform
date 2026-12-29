"""Plotly chart builders with one consistent palette."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

NAVY, TEAL, GREEN, RED, AMBER = "#14315c", "#5b8bd0", "#1a7f4e", "#c0392b", "#d98e04"
STATUS_COLOURS = {"Delivered": GREEN, "In transit": TEAL, "Booked": AMBER, "Cancelled": RED}


def crore(frame, *columns):
    """Indian readers think in crore, not millions."""
    return frame.assign(**{c: frame[c] / 1e7 for c in columns})


def show(fig, height: int = 340) -> None:
    fig.update_layout(paper_bgcolor="white", plot_bgcolor="white", title_font=dict(size=15, color=NAVY),
                      font=dict(color="#3d4860"))
    fig.update_layout(height=height, margin=dict(l=16, r=24, t=48, b=16), legend_title_text="",
                      legend=dict(orientation="h", y=-0.2), hovermode="closest")
    st.plotly_chart(fig, width="stretch")


def bars(frame, x, y, title, colour=NAVY, horizontal=False, ylabel="INR"):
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
    frame = crore(frame, "revenue", "cost")
    fig = go.Figure([go.Bar(name="Revenue", x=frame[x], y=frame.revenue, marker_color=NAVY),
                     go.Bar(name="Cost", x=frame[x], y=frame.cost, marker_color=TEAL)])
    fig.update_layout(title=title, barmode="group", yaxis_title="₹ crore")
    fig.update_traces(hovertemplate="%{x}: ₹%{y:,.2f} Cr")
    fig.update_xaxes(type="category")
    return fig


def profit_line(frame, x, title):
    frame = crore(frame, "gross_profit")
    colours = [GREEN if v >= 0 else RED for v in frame.gross_profit]
    fig = go.Figure(go.Scatter(x=frame[x], y=frame.gross_profit, mode="lines+markers",
                               line=dict(color=NAVY), marker=dict(color=colours, size=10)))
    fig.update_layout(title=title, yaxis_title="₹ crore")
    fig.update_traces(hovertemplate="%{x}: ₹%{y:,.2f} Cr<extra></extra>")
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(type="category")
    return fig


def status_donut(counts, title):
    fig = px.pie(counts, names="status", values="jobs", hole=0.55, title=title,
                 color="status", color_discrete_map=STATUS_COLOURS)
    fig.update_traces(textinfo="value+percent")
    return fig
