"""Regenerate docs/DATA_QUALITY_REPORT.md from the dataset in data/."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.currency import default_rates  # noqa: E402
from src.data_cleaning import clean_shipments  # noqa: E402
from src.data_loader import find_dataset, load_raw  # noqa: E402
from src.reporting import markdown_report  # noqa: E402

path = find_dataset()
if path is None:
    sys.exit("No dataset found in data/.")
report = markdown_report(clean_shipments(load_raw(path)), default_rates())
(ROOT / "docs" / "DATA_QUALITY_REPORT.md").write_text(report, encoding="utf-8")
print(report)
