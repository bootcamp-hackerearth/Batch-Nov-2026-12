
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class ComputedValues:
    store_id: str
    business_date: date
    kpi_id: str
    kpi_version: int
    value: Decimal|None
    status: str
    computed_at: datetime
