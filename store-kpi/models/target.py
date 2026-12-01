
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class TargetPerDateFormat:
    format: str
    month: date
    kpi_id: str
    target_value: Decimal