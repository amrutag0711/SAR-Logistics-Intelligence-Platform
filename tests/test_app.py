"""End-to-end: every page renders and the CRM saves, using the real dataset when present."""
import pytest
from streamlit.testing.v1 import AppTest

from src import analytics
from src.components.sidebar import PAGES
from src.currency import convert_to_inr, default_rates
from src.data_cleaning import clean_shipments
from src.data_loader import find_dataset, load_raw

pytestmark = pytest.mark.skipif(find_dataset() is None, reason="dataset not present in data/")


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "crm.db"))
    for name in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "APP_PASSWORD"):
        monkeypatch.setenv(name, "")
    return AppTest.from_file("../app.py", default_timeout=90).run()


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(app, page):
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception, [e.message for e in app.exception]


def test_zone_filter_updates_kpis_and_survives_navigation(app):
    before = next(m.value for m in app.markdown if 'class="kpi-row"' in m.value)
    app.sidebar.multiselect(key="f_zone").set_value(["West"]).run()
    after = next(m.value for m in app.markdown if 'class="kpi-row"' in m.value)
    assert before != after and not app.exception
    app.sidebar.radio[0].set_value("Methodology & Settings").run()
    app.sidebar.radio[0].set_value("Regional Performance").run()
    assert app.sidebar.multiselect(key="f_zone").value == ["West"]
    next(b for b in app.sidebar.button if b.label == "Reset filters").click().run()
    assert app.sidebar.multiselect(key="f_zone").value == []


def test_crm_add_through_ui(app):
    app.sidebar.radio[0].set_value("Enquiry CRM").run()
    values = {"Customer name *": "Test Co", "Contact (email or phone) *": "a@b.in",
              "Expected volume *": "1 FCL", "Origin *": "INNSA", "Destination *": "DEHAM"}
    for label, value in values.items():
        next(t for t in app.text_input if t.label == label).set_value(value)
    next(b for b in app.button if b.label == "Save enquiry").click().run()
    assert not app.exception
    assert any("Enquiry added" in s.value for s in app.success)


def test_real_dataset_reconciles():
    result = clean_shipments(load_raw(find_dataset()))
    jobs = analytics.add_month(convert_to_inr(result.cleaned, default_rates()))
    assert len(result.cleaned) + len(result.excluded) == len(result.raw)
    assert analytics.reconcile(jobs).reconciles.all()
