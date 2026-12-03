
from datetime import date, datetime
from statistics import median

from models.store import StoreMaster
from models.kpi_value import ComputedValues


def fair_comparison(
    stores: list[StoreMaster],
    computed_values: list[ComputedValues],
    kpi_id: str,
    business_date:date


) -> dict:

    # Step 1: Create a lookup for computed KPI values
    kpi_lookup = {
    result.store_id: result.value
    for result in computed_values
    if (
        result.value is not None
        and result.kpi_id == kpi_id
        and result.business_date == business_date
    )
     }

    # Step 2: Group KPI values by store format
    stores_by_format = {}

    for store in stores:

        if store.store_id not in kpi_lookup:
            continue

        if store.format not in stores_by_format:
            stores_by_format[store.format] = {}

        stores_by_format[store.format][store.store_id] = (
            kpi_lookup[store.store_id]
        )

    # Step 3: Calculate comparison for each format
    comparison_results = {}

    for store_format, store_values in stores_by_format.items():

        if len(store_values) < 3:
            comparison_results[store_format] = {
                "available": False,
                "reason": "At least 3 stores are required",
                "median": None,
                "results": {}
            }
            continue

        format_median = median(store_values.values())

        if format_median <= 0:
            raise ValueError("Format median must be positive")

        results = {}

        for store_id, value in store_values.items():
            index = (value / format_median) * 100.0
            results[store_id] = index

        comparison_results[store_format] = {
            "available": True,
            "reason": None,
            "median": format_median,
            "results": results
        }

    return comparison_results


if __name__ == "__main__":


    # 1. Create StoreMaster objects
    stores = [
        StoreMaster("S001", "Small", 1500, "Kerala", date(2023, 1, 1)),
        StoreMaster("S002", "Small", 1800, "Kerala", date(2023, 1, 1)),
        StoreMaster("S003", "Small", 1600, "Kerala", date(2023, 1, 1)),
        StoreMaster("S004", "Medium", 2500, "Kerala", date(2023, 1, 1)),
        StoreMaster("S005", "Medium", 2800, "Kerala", date(2023, 1, 1)),
        StoreMaster("S006", "Medium", 3000, "Kerala", date(2023, 1, 1))
    ]

    # 2. Create ComputedValues objects
    computed_values = [

        # sales_per_sqft - 2 December
        ComputedValues(
            "S001", date(2026, 12, 2), "sales_per_sqft", 1,
            20, "on_track", datetime.now()
        ),
        ComputedValues(
            "S002", date(2026, 12, 2), "sales_per_sqft", 1,
            25, "on_track", datetime.now()
        ),
        ComputedValues(
            "S003", date(2026, 12, 2), "sales_per_sqft", 1,
            30, "on_track", datetime.now()
        ),

        # Medium stores
        ComputedValues(
            "S004", date(2026, 12, 2), "sales_per_sqft", 1,
            40, "on_track", datetime.now()
        ),
        ComputedValues(
            "S005", date(2026, 12, 2), "sales_per_sqft", 1,
            45, "on_track", datetime.now()
        ),
        ComputedValues(
            "S006", date(2026, 12, 2), "sales_per_sqft", 1,
            50, "on_track", datetime.now()
        ),

        # Different KPI - should be excluded
        ComputedValues(
            "S001", date(2026, 12, 2), "conversion_rate", 1,
            15, "on_track", datetime.now()
        ),

        # Different date - should be excluded
        ComputedValues(
            "S001", date(2026, 12, 3), "sales_per_sqft", 1,
            35, "on_track", datetime.now()
        )
    ]

    # 3. Select the KPI and date for comparison
    kpi_id = "sales_per_sqft"
    business_date = date(2026, 12, 2)

    # 4. Call fair_comparison()
    result = fair_comparison(
        stores=stores,
        computed_values=computed_values,
        kpi_id=kpi_id,
        business_date=business_date
    )

    # 5. Print results
    print(result)
    # Step 4: Print results
    for store_format, comparison in result.items():

        print(f"\nFormat: {store_format}")
        print("Available:", comparison["available"])
        print("Median:", comparison["median"])
        print("Results:", comparison["results"])
