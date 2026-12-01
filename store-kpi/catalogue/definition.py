from dataclasses import dataclass
from datetime import date


@dataclass
class Catalogue:
    kpi_id: str
    version: int
    name: str
    formula: str
    unit: str
    higher_is_better: bool
    owner: str
    effective_from: date