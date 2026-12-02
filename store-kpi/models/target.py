
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class TargetPerDateFormat:
    format: str
    month: date
    kpi_id: str
    target_value: Decimal
if __name__ == "__main__":

    target = TargetPerDateFormat(
        format="Medium",
        month=date(2026, 12, 1),
        kpi_id="sales_per_sqft",
        target_value=Decimal("250.00")
    )

    print("Target Per Date Format:")
    print("Format:", target.format)
    print("Month:", target.month)
    print("KPI ID:", target.kpi_id)
    print("Target Value:", target.target_value)