"""Five mandatory KPI cards."""
import streamlit as st


def inr(value) -> str:
    """Indian-style compact currency: crore and lakh."""
    if value is None or value != value:
        return "—"
    sign, v = ("-" if value < 0 else ""), abs(value)
    if v >= 1e7:
        return f"{sign}₹{v / 1e7:,.2f} Cr"
    if v >= 1e5:
        return f"{sign}₹{v / 1e5:,.2f} L"
    return f"{sign}₹{v:,.0f}"


def render(k: dict) -> None:
    profit = k["gross_profit"]
    tone = "" if profit is None else ("good" if profit >= 0 else "bad")
    cards = [
        ("Total Revenue (INR)", inr(k["revenue"]), "", "Cancelled jobs excluded"),
        ("Gross Profit (INR)", inr(profit), tone, "Revenue − Cost"),
        ("GP %", "—" if k["gp_percent"] is None else f"{k['gp_percent']:.2f}%", tone, "Weighted: ΣGP ÷ ΣRevenue"),
        ("Number of Jobs", f"{k['jobs']:,}", "", "Unique job numbers"),
        ("Avg. Invoice → Payment",
         "—" if k["avg_payment_days"] is None else f"{k['avg_payment_days']:.1f} days", "",
         f"{k['paid_invoices']} paid invoices"),
    ]
    html = "".join(f'<div class="kpi"><div class="kpi-label">{label}</div>'
                   f'<div class="kpi-value {cls}">{value}</div><div class="kpi-note">{note}</div></div>'
                   for label, value, cls, note in cards)
    st.markdown(f'<div class="kpi-row">{html}</div>', unsafe_allow_html=True)
