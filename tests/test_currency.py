import math

import pytest

from conftest import shipment
from src.analytics import kpis
from src.currency import RateTable


def test_same_rate_for_revenue_and_cost(run):
    _, jobs = run(shipment(currency="USD", revenue=100, cost=80))
    assert (jobs.revenue_inr.iloc[0], jobs.cost_inr.iloc[0], jobs.gp_inr.iloc[0]) == (9000, 7200, 1800)


def test_mixed_currencies_are_converted_before_adding(run):
    _, jobs = run(shipment(job_no="SAR1"), shipment(job_no="SAR2", currency="AED", revenue=10, cost=8))
    assert kpis(jobs)["revenue"] == 1000 + 250


def test_missing_rate_makes_totals_unknown(run):
    _, jobs = run(shipment(job_no="SAR1"), shipment(job_no="SAR2", currency="USD"),
                  rates=RateTable({}, "", ""))
    k = kpis(jobs)
    assert k["revenue"] is None and k["gross_profit"] is None and k["jobs"] == 2
    assert math.isnan(jobs.revenue_inr.iloc[1])


def test_rates_must_be_positive():
    with pytest.raises(ValueError):
        RateTable({"USD": -1}, "d", "s")
