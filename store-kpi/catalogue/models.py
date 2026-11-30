from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class KPIDefinition:
    """
    Domain model representing a governed KPI definition from the 'kpi_definition' table.
    Supports versioning and effective-date governance (F-01, F-07).
    """

    kpi_id: str
    version: int
    name: str
    formula: str
    unit: str
    higher_is_better: bool
    owner: str
    effective_from: date
    effective_to: Optional[date] = field(default=None)

    def __post_init__(self) -> None:
        if not self.kpi_id or not self.kpi_id.strip():
            raise ValueError("kpi_id cannot be empty.")
        if self.version < 1:
            raise ValueError(f"version must be >= 1, got {self.version}.")
        if not self.name or not self.name.strip():
            raise ValueError("name cannot be empty.")
        if not self.formula or not self.formula.strip():
            raise ValueError("formula cannot be empty.")
        if not self.owner or not self.owner.strip():
            raise ValueError("owner cannot be empty.")
        if self.effective_to is not None and self.effective_to < self.effective_from:
            raise ValueError(
                f"effective_to ({self.effective_to}) cannot precede effective_from ({self.effective_from})."
            )

    def is_effective_on(self, business_date: date) -> bool:
        """Return True if this KPI version is active on the given business_date."""
        if business_date < self.effective_from:
            return False
        if self.effective_to is not None and business_date > self.effective_to:
            return False
        return True

    def to_dict(self) -> dict:
        """Serialize model fields for JSON API responses or persistence."""
        return {
            "kpi_id": self.kpi_id,
            "version": self.version,
            "name": self.name,
            "formula": self.formula,
            "unit": self.unit,
            "higher_is_better": self.higher_is_better,
            "owner": self.owner,
            "effective_from": self.effective_from.isoformat(),
            "effective_to": self.effective_to.isoformat() if self.effective_to else None,
        }

    @classmethod
    def from_dict(cls, row: dict) -> "KPIDefinition":
        """Construct a KPIDefinition instance from a database row or dictionary."""
        eff_from = row["effective_from"]
        if isinstance(eff_from, str):
            eff_from = date.fromisoformat(eff_from)

        eff_to = row.get("effective_to")
        if isinstance(eff_to, str):
            eff_to = date.fromisoformat(eff_to)

        return cls(
            kpi_id=str(row["kpi_id"]),
            version=int(row["version"]),
            name=str(row["name"]),
            formula=str(row["formula"]),
            unit=str(row["unit"]),
            higher_is_better=bool(row["higher_is_better"]),
            owner=str(row["owner"]),
            effective_from=eff_from,
            effective_to=eff_to,
        )