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
class KPIValue:
    store_id: str
    business_date: date
    kpi_id: str
    kpi_version: int
    value: Optional[float]
    status: str = "INCOMPLETE"
    computed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if not self.store_id or not self.store_id.strip():
            raise ValueError("store_id cannot be empty.")
        if not self.kpi_id or not self.kpi_id.strip():
            raise ValueError("kpi_id cannot be empty.")
        if self.kpi_version < 1:
            raise ValueError(f"kpi_version must be >= 1, got {self.kpi_version}.")
        if self.status not in VALID_KPI_STATUSES:
            raise ValueError(
                f"Invalid status '{self.status}'. Must be one of {sorted(VALID_KPI_STATUSES)}."
            )
        if self.value is None and self.status in {"ON_TRACK", "WATCH", "OFF_TRACK"}:
            raise ValueError(
                f"status cannot be '{self.status}' when value is None."
            )

    @property
    def is_available(self) -> bool:
        return self.value is not None

    def to_dict(self) -> dict:
        return {
            "store_id": self.store_id,
            "business_date": self.business_date.isoformat(),
            "kpi_id": self.kpi_id,
            "kpi_version": self.kpi_version,
            "value": self.value,
            "status": self.status,
            "computed_at": self.computed_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, row: dict) -> "KPIValue":
        b_date = row["business_date"]
        if isinstance(b_date, str):
            b_date = date.fromisoformat(b_date)

        comp_at = row.get("computed_at")
        if isinstance(comp_at, str):
            comp_at = datetime.fromisoformat(comp_at)
        elif comp_at is None:
            comp_at = datetime.now(timezone.utc)

        raw_val = row.get("value")
        val = None if raw_val in (None, "", "NULL") else float(raw_val)

        return cls(
            store_id=str(row["store_id"]),
            business_date=b_date,
            kpi_id=str(row["kpi_id"]),
            kpi_version=int(row["kpi_version"]),
            value=val,
            status=str(row.get("status", "INCOMPLETE")),
            computed_at=comp_at,
        )


@dataclass(frozen=True)
class Target:
    format: str
    month: str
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
        return (
            self.format == store_format
            and self.month == business_date.strftime("%Y-%m")
            and self.kpi_id == kpi_id
        )

    def to_dict(self) -> dict:
        return {
            "format": self.format,
            "month": self.month,
            "kpi_id": self.kpi_id,
            "target_value": self.target_value,
        }

    @classmethod
    def from_dict(cls, row: dict) -> "Target":
        raw_month: Union[str, date] = row["month"]
        if isinstance(raw_month, date):
            month_str = raw_month.strftime("%Y-%m")
        else:
            month_str = str(raw_month).strip()
            if len(month_str) == 10 and month_str[4] == "-" and month_str[7] == "-":
                month_str = month_str[:7]

        return cls(
            format=str(row["format"]),
            month=month_str,
            kpi_id=str(row["kpi_id"]),
            target_value=float(row["target_value"]),
        )