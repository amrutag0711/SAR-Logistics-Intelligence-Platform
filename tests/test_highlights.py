from datetime import date

from conftest import shipment
from src import highlights


def test_needs_attention_counts_and_values(run):
    _, jobs = run(
        shipment(job_no="SAR1", invoice_date="01/10/2026", payment_date=None),
        shipment(job_no="SAR2", revenue=100, cost=150),
        shipment(job_no="SAR3", invoice_date=None, payment_date=None))
    items = highlights.needs_attention(jobs, date(2026, 12, 15))
    assert [(i["count"], i["value"]) for i in items] == [(1, 1000), (1, 50), (1, 1000)]


def test_leader_change_is_reported_only_when_it_happens(run):
    steady = shipment(job_no="SAR1", revenue=2000, cost=1000, salesperson="Asha Rao")
    typo = shipment(job_no="SAR2", revenue=50000, cost=5000, salesperson="Ravi Das",
                    branch="Delhi", zone="North")
    notes = highlights.leader_changes(run(steady, typo)[1])
    assert any("Ravi Das" in n and "Asha Rao" in n for n in notes)
    assert highlights.leader_changes(run(steady)[1]) == []