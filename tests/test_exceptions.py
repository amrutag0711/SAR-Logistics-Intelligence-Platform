from datetime import date

from conftest import shipment
from src import exceptions


def test_unpaid_strictly_over_60_days(run):
    _, jobs = run(
        shipment(job_no="SAR61", invoice_date="15/10/2026", payment_date=None),
        shipment(job_no="SAR60", invoice_date="16/10/2026", payment_date=None),
        shipment(job_no="SARPAID", invoice_date="15/10/2026", payment_date="01/11/2026"))
    assert list(exceptions.overdue_unpaid(jobs, date(2026, 12, 15)).job_no) == ["SAR61"]


def test_negative_margin(run):
    _, jobs = run(shipment(job_no="SAR1", revenue=100, cost=150), shipment(job_no="SAR2"),
                  shipment(job_no="SAR3", revenue=100, cost=150, status="Cancelled"))
    table = exceptions.negative_margin(jobs)
    assert list(table.job_no) == ["SAR1"] and table.amount_inr.iloc[0] == -50


def test_delivered_without_invoice(run):
    _, jobs = run(shipment(job_no="SAR1", invoice_date=None, payment_date=None),
                  shipment(job_no="SAR2", invoice_date=None, payment_date=None, status="In transit"))
    assert list(exceptions.delivered_not_invoiced(jobs).job_no) == ["SAR1"]


def test_every_category_has_required_columns(run):
    _, jobs = run(shipment())
    for table in exceptions.all_exceptions(jobs, date(2026, 12, 15)).values():
        assert list(table.columns) == exceptions.COLUMNS
