"""Load the raw shipment workbook without altering any values."""
from __future__ import annotations

import io
from pathlib import Path

import openpyxl
import pandas as pd

from config import DATA_DIR, DATA_FILENAME, get_setting
from src.validation import validate_columns


class DatasetError(Exception):
    """Raised when the dataset is missing or malformed."""


def find_dataset() -> Path | None:
    configured = get_setting("SAR_DATA_PATH")
    if configured:
        path = Path(configured)
        if not path.is_file():
            raise DatasetError(f"SAR_DATA_PATH points to a missing file: {path}")
        return path
    preferred = DATA_DIR / DATA_FILENAME
    if preferred.is_file():
        return preferred
    others = sorted(p for p in DATA_DIR.glob("*.xlsx") if not p.name.startswith("~$"))
    return others[0] if others else None


def load_raw(source: Path | bytes) -> pd.DataFrame:
    """Return cell values exactly as stored (object dtype), plus the Excel row number."""
    handle = io.BytesIO(source) if isinstance(source, bytes) else source
    try:
        workbook = openpyxl.load_workbook(handle, read_only=True, data_only=True)
    except Exception as exc:
        raise DatasetError(f"Could not open the Excel file: {exc}") from exc
    rows = workbook.worksheets[0].iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else "" for h in next(rows, [])]
    errors = validate_columns(header)
    if errors:
        raise DatasetError("; ".join(errors))
    records, numbers = [], []
    for number, row in enumerate(rows, start=2):
        if any(v is not None for v in row):
            records.append(row)
            numbers.append(number)
    workbook.close()
    if not records:
        raise DatasetError("The dataset has no shipment rows.")
    frame = pd.DataFrame(records, columns=header, dtype=object)
    frame.insert(0, "source_row", numbers)
    return frame
