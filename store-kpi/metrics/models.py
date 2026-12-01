import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Optional, Union


VALID_KPI_STATUSES = frozenset({
    "ON_TRACK",
    "WATCH",
    "OFF_TRACK",
    "INCOMPLETE",
    "NO_TARGET",
})

_MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@dataclass(frozen=True)
class Target:
    """
    Domain model representing a governed KPI target per store format and month
    from the 'target' table (F-04, R-02).
    """

    format: str
    month: str  # Normalized 'YYYY-MM' format (e.g., '2026-11')
    kpi_id: str
    target_value: float

    def __post_init__(self) -> None:
        if not self.format or not self.format.strip():
            raise ValueError("format cannot be empty.")
        if not _MONTH_PATTERN.match(self.month):
            raise ValueError(
                f"month must be in 'YYYY-MM' format (e.g., '2026-11'), got '{self.month}'."
            )
        if not self.kpi_id or not self.kpi_id.strip():
            raise ValueError("kpi_id cannot be empty.")
        if self.target_value < 0:
            raise ValueError(
                f"target_value cannot be negative, got {self.target_value}."
            )

    def applies_to(self, store_format: str, business_date: date, kpi_id: str) -> bool:
        """Return True if this target matches the store's format, trading month, and KPI."""
        return (
            self.format == store_format
            and self.month == business_date.strftime("%Y-%m")
            and self.kpi_id == kpi_id
        )

    def to_dict(self) -> dict:
        """Serialize target record for JSON API responses or persistence."""
        return {
            "format": self.format,
            "month": self.month,
            "kpi_id": self.kpi_id,
            "target_value": self.target_value,
        }

    @classmethod
    def from_dict(cls, row: dict) -> "Target":
        """Construct a Target instance from a database row or dictionary."""
        raw_month: Union[str, date] = row["month"]
        if isinstance(raw_month, date):
            month_str = raw_month.strftime("%Y-%m")
        else:
            month_str = str(raw_month).strip()
            # Handle full ISO date strings like '2026-11-01' by slicing to 'YYYY-MM'
            if len(month_str) == 10 and month_str[4] == "-" and month_str[7] == "-":
                month_str = month_str[:7]

        return cls(
            format=str(row["format"]),
            month=month_str,
            kpi_id=str(row["kpi_id"]),
            target_value=float(row["target_value"]),
        )