"""Small hand-built fixtures (test data only; the app never uses them)."""
import pandas as pd
import pytest

from src.analytics import add_month
from src.currency import RateTable, convert_to_inr
from src.data_cleaning import clean_shipments


def shipment(**changes):
    row = {"job_no": "SAR1", "booking_date": "15/09/2026", "branch": "Mumbai", "zone": "West",
           "salesperson": "Priya Nair", "customer": "Acme", "mode": "Sea", "direction": "Export",
           "origin": "INNSA", "destination": "DEHAM", "revenue": 1000, "cost": 800,
           "currency": "INR", "invoice_date": "20/09/2026", "payment_date": "20/10/2026",
           "status": "Delivered"}
    return row | changes


def raw_frame(rows):
    frame = pd.DataFrame(rows, dtype=object)
    frame.insert(0, "source_row", range(2, len(frame) + 2))
    return frame


RATES = RateTable({"USD": 90.0, "AED": 25.0}, "2026-12-15", "test", True)


@pytest.fixture
def run():
    """Clean a list of rows and return (CleaningResult, converted jobs)."""
    def _run(*rows, rates=RATES):
        result = clean_shipments(raw_frame(list(rows)))
        return result, add_month(convert_to_inr(result.cleaned, rates))
    return _run
