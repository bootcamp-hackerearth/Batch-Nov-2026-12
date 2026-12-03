from datetime import date, datetime
from math import inf

from catalogue.kpi_definition import KPIDefinition
from catalogue.kpi_value import KPIValue
from catalogue.store import Store
from catalogue.store_daily_input import StoreDailyInput
from catalogue.kpi_catalogue import KPI_CATALOGUE
from catalogue.target_data import get_target

from config import ON_TRACK_PCT, WATCH_PCT

from datetime import date, datetime
from pipeline.load import load_daily_inputs, load_stores
from pipeline.exceptions import FutureDateError

from metrics.exceptions import UnsupportedKPIScource, StoreMismatchError

from metrics.status import _determine_status

# Maps each daily input field to the feed that supplies it (used for R-03).
SOURCE_GROUPS = {
    "net_sales": "pos",
    "transactions": "pos",
    "footfall": "footfall",
    "labour_cost": "labour",
    "shrink_value": "stock",
    "active_skus": "stock",
    "in_stock_skus": "stock",
}


def _get_source_value(source: str, daily_input: StoreDailyInput, store: Store):
    """Fetch a source value from the store master or the daily input."""
    # selling_area_sqft is not a daily input and is retrived from store definition
    if source == "selling_area_sqft":
        return store.selling_area_sqft
    if source not in SOURCE_GROUPS:
        raise UnsupportedKPIScource(f"Unsupported KPI source: {source}")
    return getattr(daily_input, source)


def _is_missing(source: str, value, completeness_flags: dict) -> bool:
    """True if the value is absent or its feed is not flagged complete (R-03)."""
    if value is None:
        return True
    if source == "selling_area_sqft":   # store master, not a feed
        return False
    return completeness_flags.get(SOURCE_GROUPS[source]) is not True

def _missing_result(definition, daily_input, computed_at) -> KPIValue:
    return KPIValue(
        store_id=daily_input.store_id,
        business_date=daily_input.business_date,
        kpi_id=definition.kpi_id,
        kpi_version=definition.version,
        value=None,
        status="missing",
        computed_at=computed_at,
    )


def compute_kpi(
    definition: KPIDefinition,
    daily_input: StoreDailyInput,
    store: Store,
    computed_at: datetime,
) -> KPIValue:
    """
    F-03: compute one KPI for one store and business date (pure function).

    value = numerator_source / denominator_source
    (multiplied by 100 when the KPI's unit is "percent")
    """
    business_date = daily_input.business_date

    if definition.effective_from > business_date:
        raise ValueError("KPI definition is not effective for this business date")
    if daily_input.store_id != store.store_id:
        raise StoreMismatchError("Store ID mismatch")

    # Fetch the two inputs.
    flags = daily_input.completeness_flags or {}
    numerator = _get_source_value(definition.numerator_source, daily_input, store)
    denominator = _get_source_value(definition.denominator_source, daily_input, store)

    # R-03: missing or incomplete input gives status missing, never zero.
    if (_is_missing(definition.numerator_source, numerator, flags)
            or _is_missing(definition.denominator_source, denominator, flags)):
        return _missing_result(definition, daily_input, computed_at)

    # A zero denominator (e.g. zero footfall) cannot give a meaningful value.
    if denominator == 0:
        return _missing_result(definition, daily_input, computed_at)

    value = numerator / denominator
    if definition.unit in ("percent", "percentage", "%"):
        value *= 100

    # Validate the target, then apply R-02.
    target_value = get_target(store.format, daily_input.business_date, definition.kpi_id)
    if target_value is None:
        raise ValueError("Target value not found")

    # if target_value != target.target_value:
    #     raise ValueError("Target value does not match definition")
    # if target.format != store.format:
    #     raise ValueError("Target format does not match store format")
    # if (target.month.year, target.month.month) != (business_date.year, business_date.month):
    #     raise ValueError("Target does not match business date month")

    status = _determine_status(value, target_value, definition.higher_is_better)

    return KPIValue(
        store_id=daily_input.store_id,
        business_date=business_date,
        kpi_id=definition.kpi_id,
        kpi_version=definition.version,
        value=value,
        status=status,
        computed_at=computed_at,
    )

# F-03
def get_effective_definition(definitions, kpi_id, business_date):
    """
    definitions: list of KPIDefinition objects from the catalogue
    kpi_id: the KPI ID to look up
    business_date: the date for which we want the effective definition

    Retrieve the latest effective definition of a KPI for a business date.
    Filters definitions by KPI ID and effective date, then selects
    the definition with the latest effective_from date and version.
    """

    applicable = [
        definition
        for definition in definitions
        if definition.kpi_id == kpi_id
        and definition.effective_from <= business_date
    ]

    if not applicable:
        raise ValueError(f"No effective definition found for {kpi_id}")

    return max(
        applicable,
        key=lambda d: (d.effective_from, d.version)
    )

def compute_store_kpis(
    daily_input,
    store,
    definitions,
    computed_at
):
    """
    Compute all applicable KPIs for a store on a business date.

    Retrieves the effective definition and corresponding target
    for each KPI, then calls compute_kpi() to calculate its value.

    Args:
        daily_input: Daily input data for the store.
        store: Store master object.
        definitions: List of available KPI definitions.
        computed_at: Timestamp when the computation is performed.

    Returns:
        list[KPIValue]: Computed KPI results for the store.
    """

    results = []

    kpi_ids = {
        definition.kpi_id
        for definition in definitions
    }

    for kpi_id in kpi_ids:

        definition = get_effective_definition(
            definitions,
            kpi_id,
            daily_input.business_date
        )

        result = compute_kpi(
            definition,
            daily_input,
            store,
            computed_at
        )

        results.append(result)

    return results

if __name__ == "__main__":
    # definition = KPIDefinition(
    #     kpi_id="K001",
    #     version=1,
    #     name="Conversion Rate",
    #     formula="transactions / footfall",
    #     numerator_source="transactions",
    #     denominator_source="footfall",
    #     unit="ratio",
    #     higher_is_better=True,
    #     owner="Store Operations",
    #     effective_from=date(2026, 1, 1),
    # )
    # daily_input = StoreDailyInput(
    #     store_id="S001",
    #     business_date=date(2026, 12, 2),
    #     net_sales=50000,
    #     transactions=375,
    #     footfall=1000,
    #     labour_cost=8000,
    #     shrink_value=500,
    #     active_skus=1000,
    #     in_stock_skus=950,
    #     completeness_flags={"pos": True, "footfall": True, "labour": True, "stock": True},
    # )
    # store = Store("S001", "Supermarket", 5000, "South", date(2025, 1, 1))
    # target = Target("Supermarket", date(2026, 12, 2), "K001", 0.40)

    # result = compute_kpi(definition, daily_input, store, target, datetime.now())
    # print(f"Store ID: {result.store_id}")
    # print(f"KPI ID: {result.kpi_id}")
    # print(f"Version: {result.kpi_version}")
    # print(f"Date: {result.business_date}")
    # print(f"Value: {result.value}")
    # print(f"Status: {result.status}")
    # print(f"Computed At: {result.computed_at}")


    # Running f-03 for all KPIs and stores with sample data.
    # Business date
    business_date = date(2026, 12, 2)

    # Load daily inputs and stores
    daily_inputs = load_daily_inputs(business_date)   # From load.py
    stores = load_stores()

    # Store lookup
    stores_by_id = {
        store.store_id: store
        for store in stores
    }

    # Use existing KPI catalogue
    all_definitions = KPI_CATALOGUE
    definitions_by_key = {
        (definition.kpi_id, definition.version): definition
        for definition in all_definitions
    }

    computed_at = datetime.now()

    all_results = []

    # Compute KPIs for every store
    for daily_input in daily_inputs:

        store = stores_by_id[daily_input.store_id]
        # store = stores_by_id["S002"]  # Forcing a mismatch to test error handling

        results = compute_store_kpis(
            daily_input,
            store,
            all_definitions,
            computed_at
        )

        all_results.extend(results)

    # Display results
    print("\n========== KPI COMPUTATION RESULTS ==========\n")

    for result in all_results:
        definition = definitions_by_key[(result.kpi_id, result.kpi_version)]
        print(
            f"Store: {result.store_id} | "
            f"KPI: {result.kpi_id} | "
            f"Name: {definition.name} | "
            f"Version: {result.kpi_version} | "
            f"Value: {result.value} | "
            f"Status: {result.status}"
        )

    print(f"\nTotal KPI records generated: {len(all_results)}")
