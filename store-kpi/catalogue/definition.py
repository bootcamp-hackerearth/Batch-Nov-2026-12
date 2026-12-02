from dataclasses import dataclass
from datetime import date


@dataclass
class KPIDefinition:
    kpi_id: str
    version: int
    name: str
    formula :str
    numerator_source: str
    denominator_source: str
    unit: str
    higher_is_better: bool
    owner: str
    effective_from: date
if __name__ == "__main__":
    kpi = KPIDefinition(
        kpi_id="001",
        version=1,
        name="Conversion Rate",
        formula="conversion_rate = transactions / footfall",
        numerator_source="transactions",
        denominator_source="footfall",
        unit="Percentage",
        higher_is_better=True,
        owner="Nevin",
        effective_from=date(2025, 1, 1)
    )

    print(f"KPI ID: {kpi.kpi_id}")
    print(f"Version: {kpi.version}")
    print(f"Name: {kpi.name}")
    print(f"Formula: {kpi.formula}")
    print(f"Numerator Source: {kpi.numerator_source}")
    print(f"Denominator Source: {kpi.denominator_source}")
    print(f"Unit: {kpi.unit}")
    print(f"Higher is Better: {kpi.higher_is_better}")
    print(f"Owner: {kpi.owner}")
    print(f"Effective From: {kpi.effective_from}")
    kpi.version = 2
    print(f"Updated Version: {kpi.version}")