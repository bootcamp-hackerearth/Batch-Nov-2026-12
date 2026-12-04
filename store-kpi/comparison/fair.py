
from statistics import median
from collections import defaultdict

from comparison.exceptions import InsufficientStoresError
from config import MIN_FORMAT_STORES

from datetime import datetime


def calculate_fair_comparison(stores, kpi_values, kpi_id, business_date):
    """
    Calculate fair comparison indices for a per-square-foot KPI.

    stores: a list of store objects.
    kpi_values: computed kpi values.
    kpi_id: the kpi on which comparison is to be performed.
    business_date: date for which calculation is to be done.
    
    Stores are compared only against other stores of the same format.
    A minimum of 3 stores is required for each format.
    """

    # Map store IDs to Store objects
    store_map = {
        store.store_id: store
        for store in stores
    }

    # Group KPI values by store format
    format_values = defaultdict(list)

    # Keep track of each store's KPI value
    store_values = {}

    for kpi in kpi_values:

        if (kpi.kpi_id != kpi_id or kpi.business_date != business_date or kpi.value is None):
            continue

        store = store_map.get(kpi.store_id)

        if store is None:
            continue

        format_values[store.format].append(kpi.value)
        store_values[kpi.store_id] = kpi.value

    results = {}

    # Calculate comparison separately for each format
    for store_format, values in format_values.items():

        # R-06: At least 3 stores are required
        format_store_count = sum(
            1 for store in stores
            if store.format == store_format
        )

        if format_store_count < MIN_FORMAT_STORES:
            raise InsufficientStoresError(
                f"Format '{store_format}' has only {format_store_count} stores. "
                f"At least {MIN_FORMAT_STORES} are required."
            )

        format_median = median(values)

        # Avoid division by zero
        if format_median == 0:
            continue

        for store_id, store in store_map.items():

            if store.format != store_format:
                continue

            actual_value = store_values.get(store_id)

            if actual_value is None:
                continue

            comparison_index = (
                actual_value / format_median
            ) * 100

            results[store_id] = {
                "store_format": store_format,
                "kpi_value": actual_value,
                "format_median": format_median,
                "comparison_index": round(comparison_index, 2)
            }

    return results

if __name__ == "__main__":

    from datetime import date
    from catalogue.store import Store
    from catalogue.kpi_value import KPIValue

    # Sample stores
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

    results = calculate_fair_comparison(
        stores,
        kpi_values,
        "KPI006",
        date(2026, 12, 2)
    )

    # Display results
    for store_id, result in results.items():
        print(f"\nStore: {store_id}")
        print(f"Format: {result['store_format']}")
        print(f"KPI Value: {result['kpi_value']}")
        print(f"Format Median: {result['format_median']}")
        print(f"Comparison Index: {result['comparison_index']}")