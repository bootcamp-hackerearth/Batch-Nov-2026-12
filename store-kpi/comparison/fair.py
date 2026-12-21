from statistics import median
from comparison.exceptions import InsufficientStoresError
from config import MIN_FORMAT_STORES

def calculate_fair_comparison(stores, kpi_values, store_id, kpi_id, business_date):
    """
    Calculate the format-adjusted index for one store.
    This is to see how requested store performs against all stores in its same format.

    stores: stores belonging to the requested store's format.
    kpi_values: KPI values for the requested date.
    store_id: store for which comparison is required.
    kpi_id: KPI being compared.
    business_date: date of comparison.
    """

    # R-06: At least 3 stores are required
    if len(stores) < MIN_FORMAT_STORES:
        raise InsufficientStoresError(
            "At least 3 stores are required in this format."
        )

    # Get KPI values for the specified KPI and date
    values = {}

    for kpi in kpi_values:
        if (kpi.kpi_id == kpi_id and
            kpi.business_date == business_date and
            kpi.value is not None):

            values[kpi.store_id] = kpi.value

    # Get the requested store's KPI value
    store_value = values.get(store_id)

    if store_value is None:
        return None

    # Collect KPI values of stores in the same format
    format_values = [
        values[store.store_id]
        for store in stores
        if store.store_id in values
    ]

    if len(format_values) < MIN_FORMAT_STORES:
        raise InsufficientStoresError(
            "At least 3 stores with valid KPI values are required."
        )

    # Calculate format median
    format_median = median(format_values)

    if format_median == 0:
        return None

    # Calculate comparison index
    comparison_index = (store_value / format_median) * 100

    return round(comparison_index, 2)

if __name__ == "__main__":

    from datetime import date, datetime
    from catalogue.store import Store
    from catalogue.kpi_value import KPIValue

    # Sample stores (same format)
    stores = [
        Store("S001", "Supermarket", 1500, "North", date(2020, 1, 1)),
        Store("S002", "Supermarket", 2000, "North", date(2020, 1, 1)),
        Store("S003", "Supermarket", 1800, "South", date(2020, 1, 1)),
    ]

    # Sample KPI values
    computed_at = datetime.now()

    kpi_values = [
        KPIValue("S001", date(2026, 12, 2), "KPI006", 1, 100, "on_track", computed_at),
        KPIValue("S002", date(2026, 12, 2), "KPI006", 1, 120, "on_track", computed_at),
        KPIValue("S003", date(2026, 12, 2), "KPI006", 1, 140, "on_track", computed_at),
    ]

    # Compare S001
    try:
        result = calculate_fair_comparison(
            stores,
            kpi_values,
            "S001",
            "KPI006",
            date(2026, 12, 2)
        )

        print("Store: S001")
        print(f"Comparison Index: {result}")

    except InsufficientStoresError as e:
        print(e)
