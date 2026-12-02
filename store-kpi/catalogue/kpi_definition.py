from datetime import date

class KPIDefinition:

    def __init__(self, kpi_id: str, version: int, name: str, formula: str, unit: str,
                 higher_is_better: bool, owner: str, effective_from: date):
        self.kpi_id = kpi_id
        self.version = version
        self.name = name
        self.formula = formula
        self.unit = unit
        self.higher_is_better = higher_is_better
        self.owner = owner
        self.effective_from = effective_from


if __name__ == "__main__":
    kpi = KPIDefinition(
        kpi_id="KPI001",
        version=1,
        name="Conversion Rate",
        formula="conversion_rate = transactions / footfall",
        unit="Percentage",
        higher_is_better=True,
        owner="John Doe",
        effective_from=date(2023, 1, 1)
    )

    print(f"KPI ID: {kpi.kpi_id}")
    print(f"Version: {kpi.version}")
    print(f"Name: {kpi.name}")
    print(f"Formula: {kpi.formula}")
    print(f"Unit: {kpi.unit}")
    print(f"Higher is Better: {kpi.higher_is_better}")
    print(f"Owner: {kpi.owner}")
    print(f"Effective From: {kpi.effective_from}")
    kpi.version = 2
    print(f"Updated Version: {kpi.version}")
