from datetime import date

import pytest

from src.database import DatabaseError, SQLiteRepository, follow_ups, pipeline_stats
from src.reporting import safe_csv
from src.validation import validate_columns, validate_enquiry

GOOD = {"customer": "Acme", "contact": "buyer@acme.in", "mode": "Sea", "origin": "INNSA",
        "destination": "DEHAM", "expected_volume": "2 x 40ft", "stage": "New",
        "follow_up_date": date(2026, 12, 29), "salesperson_name": "Priya"}


def test_valid_enquiry():
    assert validate_enquiry(GOOD) == []


@pytest.mark.parametrize("field,value", [
    ("customer", " "), ("contact", "abc"), ("mode", "Road"), ("stage", "Open"),
    ("follow_up_date", None), ("destination", "innsa"), ("expected_volume", "")])
def test_invalid_enquiry(field, value):
    assert validate_enquiry(GOOD | {field: value})


def test_dataset_columns():
    assert validate_columns(["job_no"])


def test_crud_persists_across_connections(tmp_path):
    path = tmp_path / "crm.db"
    new_id = SQLiteRepository(path).create(GOOD)
    repo = SQLiteRepository(path)
    assert repo.list()[0]["customer"] == "Acme"
    repo.update(new_id, GOOD | {"stage": "Won"})
    assert repo.list()[0]["stage"] == "Won"
    repo.delete(new_id)
    assert repo.list() == []
    with pytest.raises(DatabaseError):
        repo.delete(new_id)
    with pytest.raises(ValueError):
        repo.create(GOOD | {"customer": ""})


def test_follow_ups_and_stats():
    rows = [{"stage": "New", "follow_up_date": "2026-12-29"},
            {"stage": "Quoted", "follow_up_date": "2026-12-01"},
            {"stage": "Won", "follow_up_date": "2026-12-01"},
            {"stage": "Lost", "follow_up_date": "2026-12-29"}]
    due, overdue = follow_ups(rows, date(2026, 12, 29))
    assert (len(due), len(overdue)) == (1, 1)
    assert pipeline_stats(rows)["win_rate"] == 50


def test_csv_export_neutralises_formulas():
    import pandas as pd

    assert b"'=cmd" in safe_csv(pd.DataFrame({"a": ["=cmd"]}))
