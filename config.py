"""Central configuration: paths, business rules and reference exchange rates."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DATA_DIR = BASE_DIR / "data"
DATA_FILENAME = "AI Product Engineer Intern Assignment Dataset.xlsx"
SQLITE_PATH = BASE_DIR / "local_crm.db"

EXPECTED_COLUMNS = [
    "job_no", "booking_date", "branch", "zone", "salesperson", "customer", "mode",
    "direction", "origin", "destination", "revenue", "cost", "currency",
    "invoice_date", "payment_date", "status",
]
VALID_MODES = {"sea": "Sea", "air": "Air"}
VALID_DIRECTIONS = {"import": "Import", "export": "Export"}
VALID_STATUSES = {
    "booked": "Booked", "in transit": "In transit",
    "delivered": "Delivered", "cancelled": "Cancelled",
}
OVERDUE_DAYS = 60
# A row whose revenue/cost ratio is outside this band is flagged as a suspected keying error.
SUSPECT_RATIO_HIGH = 2.0
SUSPECT_RATIO_LOW = 0.6

# REFERENCE rates (INR per 1 unit). NOT supplied or approved by SAR Group.
DEFAULT_FX = {
    "rates": {
        "USD": round(98.7385 / 1.0733, 4),
        "AED": round(98.7385 / 1.0733 / 3.6725, 4),
    },
    "effective_date": "2026-12-15",
    "source": (
        "ECB euro reference rates of 15 Dec 2026 (EUR/USD 1.0733, EUR/INR 98.7385), "
        "crossed to USD/INR; AED derived from the 3.6725 AED per USD peg"
    ),
    "source_url": "https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261215.pdf",
    "approved_by_sar": False,
}


def get_setting(name: str, default: str | None = None) -> str | None:
    """Read a setting from Streamlit secrets first, then environment variables."""
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name])
    except FileNotFoundError:
        pass  # no secrets.toml: fall back to the environment
    return os.getenv(name, default)
