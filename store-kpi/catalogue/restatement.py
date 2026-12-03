from datetime import date
from catalogue.kpi_definition import KPIDefinition


def create_restatement(catalogue, kpi_id, new_formula, effective_from):
    """
    Create a new version of an existing KPI definition.
    Previous versions are preserved.
    """

    if isinstance(effective_from, str):
        effective_from = date.fromisoformat(effective_from)

    # Find existing versions of the KPI
    existing_versions = [
        definition for definition in catalogue
        if definition.kpi_id == kpi_id
    ]

    if not existing_versions:
        raise ValueError(f"No KPI definition found for {kpi_id}")

    # Get the latest version
    latest = max(existing_versions, key=lambda item: item.version)

    if latest.formula == new_formula:
        raise ValueError("New formula is the same as the existing formula")

    if effective_from <= latest.effective_from:
        raise ValueError("Effective date must be later than the existing version")

    # Create a new KPI definition
    new_definition = KPIDefinition(
        kpi_id=latest.kpi_id,
        version=latest.version + 1,
        name=latest.name,
        formula=new_formula,
        numerator_source=latest.numerator_source,
        denominator_source=latest.denominator_source,
        unit=latest.unit,
        higher_is_better=latest.higher_is_better,
        owner=latest.owner,
        effective_from=effective_from
    )

    # Add the new version to the catalogue
    catalogue.append(new_definition)

    return new_definition


if __name__ == "__main__":

    from catalogue.kpi_catalogue import KPI_CATALOGUE
    
    print("Creating a restatement for KPI001...")

    new_definition = create_restatement(
        catalogue=KPI_CATALOGUE,
        kpi_id="KPI001",
        new_formula="100 * transactions / footfall",
        effective_from=date(2026, 12, 1)
    )

    print("\nNew definition:")
    print(new_definition)

    print("\nAll versions of KPI001:")

    for definition in KPI_CATALOGUE:
        if definition.kpi_id == "KPI001":
            print(
                f"Version: {definition.version}, "
                f"Formula: {definition.formula}, "
                f"Effective from: {definition.effective_from}"
            )