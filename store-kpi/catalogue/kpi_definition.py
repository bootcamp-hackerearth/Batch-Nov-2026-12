from datetime import date

class KPIDefinition:

    def __init__(self, kpi_id: str, version: int, name: str, formula: str, numerator_source: str,
                 denominator_source: str, unit: str, higher_is_better: bool, 
                 owner: str, effective_from: date):

        if not isinstance(kpi_id, str) or not kpi_id.strip():
            raise ValueError("KPI ID must be a non-empty string")

        if not isinstance(version, int) or isinstance(version, bool) or version <= 0:
            raise ValueError("Version must be a positive integer")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("KPI name must be a non-empty string")

        if not isinstance(formula, str) or not formula.strip():
            raise ValueError("Formula must be a non-empty string")

        if not isinstance(numerator_source, str) or not numerator_source.strip():
            raise ValueError("Numerator source must be a non-empty string")

        if not isinstance(denominator_source, str) or not denominator_source.strip():
            raise ValueError("Denominator source must be a non-empty string")

        if not isinstance(unit, str) or not unit.strip():
            raise ValueError("Unit must be a non-empty string")

        if not isinstance(higher_is_better, bool):
            raise ValueError("higher_is_better must be a boolean")

        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("Owner must be a non-empty string")

        if not isinstance(effective_from, date):
            raise ValueError("effective_from must be a valid date")
        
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
