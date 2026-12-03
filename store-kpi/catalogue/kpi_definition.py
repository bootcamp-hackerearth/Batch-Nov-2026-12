from datetime import date

class KPIDefinition:

    def __init__(self, kpi_id: str, version: int, name: str, formula: str, numerator_source: str,
                 denominator_source: str, unit: str, higher_is_better: bool, 
                 owner: str, effective_from: date):
        self.kpi_id = kpi_id
        self.version = version
        self.name = name
        self.formula = formula
        self.numerator_source = numerator_source
        self.denominator_source = denominator_source
        self.unit = unit
        self.higher_is_better = higher_is_better
        self.owner = owner
        self.effective_from = effective_from

    def __repr__(self):
        return (
            f"KPIDefinition(kpi_id = {self.kpi_id}, "
            f"version = {self.version}, "
            f"name = {self.name}, "
            f"numerator_source = {self.numerator_source}, "
            f"denominator_source = {self.denominator_source}, "
            f"unit = {self.unit}, "
            f"higher_is_better = {self.higher_is_better}, "
            f"owner = {self.owner}, "    
            f"effective_from = {self.effective_from})"         

        )


if __name__ == "__main__":
    kpi = KPIDefinition(
        kpi_id="KPI001",
        version=1,
        name="Conversion Rate",
        formula="conversion_rate = transactions / footfall",
        numerator_source="transactions",
        denominator_source="footfall",
        unit="Percentage",
        higher_is_better=True,
        owner="John Doe",
        effective_from=date(2023, 1, 1)
    )

    print(kpi)
