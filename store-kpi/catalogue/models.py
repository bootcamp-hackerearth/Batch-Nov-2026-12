from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class KPIDefinition:
    kpi_id: str
    name: str
    formula: str
    numerator_source: str
    denominator_source: Optional[str]
    unit: str
    owner: str
    version: int
    effective_from: date
    higher_is_better: bool = True
    effective_to: Optional[date] = field(default=None)

    def __post_init__(self) -> None:
        if not self.kpi_id or not self.kpi_id.strip():
            raise ValueError("kpi_id cannot be empty.")
        if not self.name or not self.name.strip():
            raise ValueError("name cannot be empty.")
        if not self.formula or not self.formula.strip():
            raise ValueError("formula cannot be empty.")
        if not self.numerator_source or not self.numerator_source.strip():
            raise ValueError("numerator_source cannot be empty.")
        if not self.owner or not self.owner.strip():
            raise ValueError("owner cannot be empty.")
        if self.version < 1:
            raise ValueError(f"version must be >= 1, got {self.version}.")
        if self.effective_to is not None and self.effective_to < self.effective_from:
            raise ValueError(
                f"effective_to ({self.effective_to}) cannot precede effective_from ({self.effective_from})."
            )

    def is_effective_on(self, business_date: date) -> bool:
        if business_date < self.effective_from:
            return False
        if self.effective_to is not None and business_date > self.effective_to:
            return False
        return True

    def to_dict(self) -> dict:
        return {
            "kpi_id": self.kpi_id,
            "name": self.name,
            "formula": self.formula,
            "numerator_source": self.numerator_source,
            "denominator_source": self.denominator_source,
            "unit": self.unit,
            "owner": self.owner,
            "version": self.version,
            "effective_from": self.effective_from.isoformat(),
            "higher_is_better": self.higher_is_better,
            "effective_to": self.effective_to.isoformat() if self.effective_to else None,
        }

    @classmethod
    def from_dict(cls, row: dict) -> "KPIDefinition":
        eff_from = row["effective_from"]
        if isinstance(eff_from, str):
            eff_from = date.fromisoformat(eff_from)

        eff_to = row.get("effective_to")
        if isinstance(eff_to, str):
            eff_to = date.fromisoformat(eff_to)

        return cls(
            kpi_id=str(row["kpi_id"]),
            name=str(row["name"]),
            formula=str(row["formula"]),
            numerator_source=str(row["numerator_source"]),
            denominator_source=row.get("denominator_source"),
            unit=str(row["unit"]),
            owner=str(row["owner"]),
            version=int(row["version"]),
            effective_from=eff_from,
            higher_is_better=bool(row.get("higher_is_better", True)),
            effective_to=eff_to,
        )