
from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class ComputedValues:
    store_id: str
    business_date: date
    kpi_id: str
    kpi_version: int
    value: float | None
    status: str
    computed_at: datetime
