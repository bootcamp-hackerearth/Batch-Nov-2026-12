from dataclasses import dataclass, replace
from datetime import date
from typing import Callable, Optional


class CatalogueGovernanceError(Exception):
    pass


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
    effective_to: Optional[date] = None

    def __post_init__(self) -> None:
        required_text = {
            "kpi_id": self.kpi_id,
            "name": self.name,
            "formula": self.formula,
            "numerator_source": self.numerator_source,
            "owner": self.owner,
        }
        for label, content in required_text.items():
            if not content or not content.strip():
                raise CatalogueGovernanceError(f"Field '{label}' must be non-empty.")

        if self.version < 1:
            raise CatalogueGovernanceError(f"Invalid version {self.version}; expected >= 1.")

        if self.effective_to and self.effective_to < self.effective_from:
            raise CatalogueGovernanceError(
                f"Date window invalid: {self.effective_from} to {self.effective_to}."
            )

    def covers_date(self, target_date: date) -> bool:
        upper_bound = self.effective_to or date.max
        return self.effective_from <= target_date <= upper_bound

    def close_on(self, end_date: date) -> "KPIDefinition":
        return replace(self, effective_to=end_date)

    def serialize(self) -> dict:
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