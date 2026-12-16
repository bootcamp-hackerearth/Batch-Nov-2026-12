
from datetime import date
from statistics import median

from database.db_models import StoreModel, KPIValueModel


def fair_comparison(
    stores: list[StoreModel],
    computed_values: list[KPIValueModel],
    kpi_id: str,
    business_date: date
) -> dict:

    # Step 1: Create lookup for computed KPI values
    kpi_lookup = {
        result.store_id: result.value
        for result in computed_values
        if (
            result.value is not None
            and result.kpi_id == kpi_id
            and result.business_date == business_date
            and result.status != "missing"
        )
    }

    # Step 2: Group KPI values by store format
    stores_by_format = {}

    for store in stores:

        stores_by_format.setdefault(store.format, {})

        if store.store_id in kpi_lookup:
            stores_by_format[store.format][store.store_id] = (
                kpi_lookup[store.store_id]
            )

    # Step 3: Calculate comparison for each format
    comparison_results = {}

    for store_format, store_values in stores_by_format.items():

        # Count all stores belonging to this format
        format_store_count = sum(
            1 for store in stores
            if store.format == store_format
        )

        if format_store_count < 3:
            comparison_results[store_format] = {
                "available": False,
                "reason": "Format has fewer than 3 stores",
                "median": None,
                "results": {}
            }
            continue

        # Check valid KPI values
        if not store_values:
            comparison_results[store_format] = {
                "available": False,
                "reason": "No valid KPI values available",
                "median": None,
                "results": {}
            }
            continue

        format_median = median(store_values.values())

        if format_median <= 0:
            raise ValueError("Format median must be positive")

        results = {}

        for store_id, value in store_values.items():

            index = float(value / format_median) * 100.0

            results[store_id] = round(index, 2)

        comparison_results[store_format] = {
            "available": True,
            "reason": None,
            "median": format_median,
            "results": results
        }

    return comparison_results
