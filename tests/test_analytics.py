import pytest

from conftest import RATES, shipment
from src import analytics


def sample():
    return [shipment(job_no="SAR1", revenue=1000, cost=800, payment_date="30/09/2026"),
            shipment(job_no="SAR2", revenue=3000, cost=2100, payment_date="20/10/2026"),
            shipment(job_no="SAR3", revenue=500, cost=400, status="Cancelled", zone="West",
                     invoice_date=None, payment_date=None)]


def test_gross_profit_and_weighted_gp_percent(run):
    k = analytics.kpis(run(*sample())[1])
    assert (k["revenue"], k["gross_profit"]) == (4000, 1100)
    assert k["gp_percent"] == pytest.approx(27.5)  # not the simple mean (20 + 30) / 2 = 25


def test_cancelled_excluded_and_jobs_unique(run):
    assert analytics.kpis(run(*sample(), sample()[0])[1])["jobs"] == 2


def test_average_payment_days(run):
    assert analytics.kpis(run(*sample())[1])["avg_payment_days"] == pytest.approx((10 + 30) / 2)


def test_filters_change_calculations(run):
    _, jobs = run(shipment(job_no="SAR1"),
                  shipment(job_no="SAR2", branch="Delhi", zone="North", revenue=5000, mode="Air",
                           direction="Import", salesperson="Arjun Singh",
                           booking_date="15/10/2026", invoice_date="20/10/2026",
                           payment_date=None))
    for filters in [{"zone": ["North"]}, {"branch": ["Delhi"]}, {"salesperson": ["Arjun Singh"]},
                    {"mode": ["Air"]}, {"direction": ["Import"]}, {"month": ["2026-10"]},
                    {"min_revenue": 2000}, {"date_from": "2026-10-01"}]:
        assert analytics.kpis(analytics.apply_filters(jobs, filters))["revenue"] == 5000, filters
    assert analytics.kpis(analytics.apply_filters(jobs, {}))["revenue"] == 6000


def test_reconciliation_and_bridge(run):
    result, jobs = run(*sample(), sample()[0])
    assert analytics.reconcile(jobs).reconciles.all()
    totals = analytics.before_after(result.raw, result.cleaned, RATES)
    assert totals["before"] == (5500, 1400)
    assert totals["after"] == (4000, 1100)
    bridge = totals["bridge"]
    assert bridge.revenue.iloc[:3].sum() == bridge.revenue.iloc[3]
