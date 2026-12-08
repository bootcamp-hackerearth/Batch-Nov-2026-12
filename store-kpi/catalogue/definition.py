
from datetime import date


class KPIDefinition:

    def __init__(self, kpi_id, version, name, formula,
                 numerator_source, denominator_source,
                 unit, higher_is_better, owner, effective_from):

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

    def create_new_version(self, new_formula, new_numerator_source,
                           new_denominator_source, new_effective_from):

        if new_effective_from <= self.effective_from:
            raise ValueError("New effective date must be later")

        new_kpi = KPIDefinition(
            kpi_id=self.kpi_id,
            version=self.version + 1,
            name=self.name,
            formula=new_formula,
            numerator_source=new_numerator_source,
            denominator_source=new_denominator_source,
            unit=self.unit,
            higher_is_better=self.higher_is_better,
            owner=self.owner,
            effective_from=new_effective_from
        )

        return new_kpi

    def __str__(self):
     return (
        f"KPI ID: {self.kpi_id}\n"
        f"Version: {self.version}\n"
        f"Name: {self.name}\n"
        f"Formula: {self.formula}\n"
        f"Numerator Source: {self.numerator_source}\n"
        f"Denominator Source: {self.denominator_source}\n"
        f"Unit: {self.unit}\n"
        f"Higher is Better: {self.higher_is_better}\n"
        f"Owner: {self.owner}\n"
        f"Effective From: {self.effective_from}"
        )

if __name__ == "__main__":

    # Original KPI definition - Version 1

    kpi_v1 = KPIDefinition(
        kpi_id="001",
        version=1,
        name="Conversion Rate",
        formula="transactions / footfall",
        numerator_source="transactions",
        denominator_source="footfall",
        unit="Percentage",
        higher_is_better=True,
        owner="Nevin",
        effective_from=date(2025, 1, 1)
    )

    # Create new KPI definition - Version 2

    kpi_v2 = kpi_v1.create_new_version(
        new_formula="completed_transactions / unique_visitors",
        new_numerator_source="completed_transactions",
        new_denominator_source="unique_visitors",
        new_effective_from=date(2026, 1, 1)
    )

    print("\n--- OLD KPI VERSION ---")
    print(kpi_v1)

    print("\n--- NEW KPI VERSION ---")
    print(kpi_v2)
