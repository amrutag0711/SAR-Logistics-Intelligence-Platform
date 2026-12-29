"""Input validation for the dataset schema and CRM enquiries."""
from __future__ import annotations

import re
from datetime import date

from config import EXPECTED_COLUMNS, VALID_MODES

STAGES = ["New", "Quoted", "Won", "Lost"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9][0-9\s\-()]{5,18}[0-9)]$")


def validate_columns(columns: list[str]) -> list[str]:
    missing = [c for c in EXPECTED_COLUMNS if c not in columns]
    return [f"Missing required columns: {', '.join(missing)}"] if missing else []


def validate_enquiry(data: dict) -> list[str]:
    """Return a list of human-readable problems; an empty list means valid."""
    errors = []
    for field, label in [("customer", "Customer name"), ("contact", "Contact information"),
                         ("origin", "Origin"), ("destination", "Destination"),
                         ("expected_volume", "Expected volume")]:
        value = str(data.get(field) or "").strip()
        if not value:
            errors.append(f"{label} is required.")
        elif len(value) > 200:
            errors.append(f"{label} must be 200 characters or fewer.")
    contact = str(data.get("contact") or "").strip()
    if contact and not (EMAIL_RE.match(contact) or PHONE_RE.match(contact)):
        errors.append("Contact must be a valid email address or phone number.")
    if data.get("mode") not in VALID_MODES.values():
        errors.append("Mode must be Sea or Air.")
    if data.get("stage") not in STAGES:
        errors.append(f"Stage must be one of: {', '.join(STAGES)}.")
    if not isinstance(data.get("follow_up_date"), date):
        errors.append("Follow-up date is required.")
    origin = str(data.get("origin") or "").strip().lower()
    if origin and origin == str(data.get("destination") or "").strip().lower():
        errors.append("Origin and destination must differ.")
    return errors
