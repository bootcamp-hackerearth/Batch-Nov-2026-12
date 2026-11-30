from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Optional


VALID_KPI_STATUSES = frozenset({
    "ON_TRACK",
    "WATCH",
    "OFF_TRACK",
    "INCOMPLETE",
    "NO_TARGET",
})


@dataclass
class KPIValue:
    """
    Domain model representing a computed daily store KPI record from 'kpi_value'.
    Links each calculated metric to the exact governed kpi_version (F-01, F-03)
    and target attainment status (F-04, R-02).
    """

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
        """True when a valid numeric KPI value was computed."""
        return self.value is not None

    def to_dict(self) -> dict:
        """Serialize computed KPI value for JSON API responses or persistence."""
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
        """Construct a KPIValue instance from a database row or dictionary."""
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