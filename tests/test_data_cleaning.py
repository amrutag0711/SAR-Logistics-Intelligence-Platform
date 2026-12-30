from datetime import date, datetime

from conftest import raw_frame, shipment
from src.data_cleaning import clean_shipments, parse_date


def types(result, job=None):
    audit = result.audit if job is None else result.audit[result.audit.job_no == job]
    return set(audit.issue_type)


def test_exact_duplicate_excluded_once():
    result = clean_shipments(raw_frame([shipment(), shipment()]))
    assert len(result.cleaned) == 1 and len(result.excluded) == 1
    assert "exact_duplicate" in types(result)


def test_conflicting_duplicate_kept_and_flagged():
    result = clean_shipments(raw_frame([shipment(), shipment(revenue=2000)]))
    assert len(result.cleaned) == 2 and len(result.excluded) == 0
    assert "conflicting_duplicate" in types(result)


def test_date_parsing():
    assert parse_date("15/10/2026") == (date(2026, 10, 15), "text")
    assert parse_date(datetime(2026, 3, 11)) == (date(2026, 3, 11), "cell")
    assert parse_date("31/02/2026") == (None, "invalid")
    assert parse_date(None) == (None, "blank")


def test_swapped_excel_date_is_restored():
    # 3 Nov read month-first by Excel becomes 11 March; text dates prove the Sep-Nov period.
    rows = [shipment(job_no="SAR1", booking_date=datetime(2026, 3, 11), invoice_date="19/11/2026",
                     payment_date=None),
            shipment(job_no="SAR2"),
            shipment(job_no="SAR3", booking_date="20/11/2026", invoice_date="25/11/2026",
                     payment_date=None)]
    result = clean_shipments(raw_frame(rows))
    assert result.cleaned.booking_date.iloc[0].date() == date(2026, 11, 3)
    assert "swapped_date" in types(result, "SAR1")


def test_invalid_date_sequences_flagged_not_changed():
    result = clean_shipments(raw_frame([shipment(invoice_date="13/09/2026", payment_date="14/08/2026")]))
    assert {"invoice_before_booking", "payment_before_invoice"} <= types(result)
    assert result.cleaned.invoice_date.iloc[0].date() == date(2026, 9, 13)


def test_missing_values_are_not_invented():
    result = clean_shipments(raw_frame([shipment(customer=None, revenue=None)]))
    assert {"missing_value", "invalid_amount"} <= types(result)
    assert result.cleaned.revenue.isna().all() and result.cleaned.customer.iloc[0] == ""


def test_name_variants_only_when_unambiguous():
    rows = [shipment(job_no="SAR1", salesperson="Rahul Sharma"),
            shipment(job_no="SAR2", salesperson="RAHUL  SHARMA"),
            shipment(job_no="SAR3", salesperson="Rahul S")]
    assert set(clean_shipments(raw_frame(rows)).cleaned.salesperson) == {"Rahul Sharma"}
    rows.append(shipment(job_no="SAR4", salesperson="Rahul Singh"))
    ambiguous = clean_shipments(raw_frame(rows)).cleaned
    assert ambiguous.set_index("job_no").salesperson["SAR3"] == "Rahul S"


def test_zone_fixed_only_with_strong_evidence():
    rows = [shipment(job_no=f"SAR{i}") for i in range(19)] + [shipment(job_no="SAR99", zone="North")]
    assert set(clean_shipments(raw_frame(rows)).cleaned.zone) == {"West"}
    split = [shipment(job_no="SAR1"), shipment(job_no="SAR2", zone="North")]
    assert set(clean_shipments(raw_frame(split)).cleaned.zone) == {"West", "North"}


def test_raw_frame_is_not_mutated():
    raw = raw_frame([shipment(salesperson="priya nair"), shipment(job_no="SAR2")])
    before = raw.copy(deep=True)
    clean_shipments(raw)
    assert raw.equals(before)


def test_booking_period_ignores_later_invoice_months():
    # A December invoice must not make 9 December a possible booking date.
    rows = [shipment(job_no="SAR1", booking_date=datetime(2026, 9, 12), invoice_date=None,
                     payment_date=None, status="Cancelled", revenue=0, cost=0),
            shipment(job_no="SAR2", invoice_date="15/12/2026", payment_date=None)]
    result = clean_shipments(raw_frame(rows))
    assert result.cleaned.booking_date.iloc[0].date() == date(2026, 9, 12)
