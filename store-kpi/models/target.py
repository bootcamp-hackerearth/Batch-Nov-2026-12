
from dataclasses import dataclass
from datetime import date


@dataclass
class TargetPerDateFormat:
    format: str
    month: date
    kpi_id: str
    target_value: float
def get_target(
    targets: list[TargetPerDateFormat],
    store_format: str,
    business_date: date,
    kpi_id: str
) -> float | None:

    for target in targets:

        if (
            target.format == store_format
            and target.month.year == business_date.year
            and target.month.month == business_date.month
            and target.kpi_id == kpi_id
        ):
            return target.target_value

    return None

if __name__ == "__main__":

    target = TargetPerDateFormat(
        format="Medium",
        month=date(2026, 12, 1),
        kpi_id="sales_per_sqft",
        target_value=250.00
    )

    print("Target Per Date Format:")
    print("Format:", target.format)
    print("Month:", target.month)
    print("KPI ID:", target.kpi_id)
    print("Target Value:", target.target_value)

TARGETS = [
    TargetPerDateFormat(
        format="Medium",
        month=date(2026, 12, 1),
        kpi_id="conversion_rate",
        target_value=40.0
    ),
    TargetPerDateFormat(
        format="Large",
        month=date(2026, 12, 1),
        kpi_id="conversion_rate",
        target_value=45.0
    )
]

if __name__ == "__main__":

    target = TargetPerDateFormat(
        format="Medium",
        month=date(2026, 12, 1),
        kpi_id="sales_per_sqft",
        target_value=250.00
    )

    print("Target Per Date Format:")
    print("Format:", target.format)
    print("Month:", target.month)
    print("KPI ID:", target.kpi_id)
    print("Target Value:", target.target_value)
