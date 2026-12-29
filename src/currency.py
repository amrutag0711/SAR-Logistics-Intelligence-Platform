"""Currency conversion. Amounts in different currencies are never added unconverted."""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from config import DEFAULT_FX


@dataclass(frozen=True)
class RateTable:
    rates: dict = field(default_factory=dict)
    effective_date: str = ""
    source: str = ""
    approved_by_sar: bool = False

    def __post_init__(self):
        for code, rate in self.rates.items():
            if rate is not None and rate <= 0:
                raise ValueError(f"Exchange rate for {code} must be positive.")

    def rate_for(self, currency: str) -> float | None:
        return 1.0 if currency == "INR" else self.rates.get(currency)

    def missing(self, currencies) -> list[str]:
        return sorted({c for c in currencies if self.rate_for(c) is None})


def default_rates() -> RateTable:
    return RateTable(dict(DEFAULT_FX["rates"]), DEFAULT_FX["effective_date"],
                     DEFAULT_FX["source"], DEFAULT_FX["approved_by_sar"])


def convert_to_inr(frame: pd.DataFrame, table: RateTable) -> pd.DataFrame:
    """Add fx_rate, revenue_inr, cost_inr and gp_inr. Unknown rates give NaN, never a guess."""
    out = frame.copy()
    out["fx_rate"] = out.currency.map(table.rate_for).astype(float)
    out["revenue_inr"] = (pd.to_numeric(out.revenue, errors="coerce") * out.fx_rate).round(2)
    out["cost_inr"] = (pd.to_numeric(out.cost, errors="coerce") * out.fx_rate).round(2)
    out["gp_inr"] = (out.revenue_inr - out.cost_inr).round(2)
    return out
