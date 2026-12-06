from datetime import date, datetime

from catalogue.kpi_catalogue import KPI_CATALOGUE
from catalogue.restatement import create_restatement
from comparison.fair import calculate_fair_comparison
from comparison.exceptions import InsufficientStoresError
from metrics.compute import compute_store_kpis
from pipeline.load import load_daily_inputs, load_stores
from pipeline.validate import validate_business_date
from web.dashboard import display_dashboard


BUSINESS_DATE = date(2026, 12, 3)


def main():
    # Load sample data and validate the business date.
    validate_business_date(BUSINESS_DATE)
    stores = load_stores()
    daily_inputs = load_daily_inputs(BUSINESS_DATE)

    # Compute all KPIs for every store.
    all_results = []
    for daily_input in daily_inputs:
        store = next(s for s in stores if s.store_id == daily_input.store_id)
        results = compute_store_kpis(
            daily_input, store, KPI_CATALOGUE, datetime.now()
        )
        all_results.extend(results)

    print("\n========== KPI RESULTS ==========")
    for result in all_results:
        definition = next(
            d for d in KPI_CATALOGUE
            if d.kpi_id == result.kpi_id and d.version == result.kpi_version
        )
        print(
            f"{result.store_id} | {definition.name} | "
            f"{result.value} | {result.status}"
        )

    # Compare sales per square foot between stores of the same format.
    print("\n========== FAIR COMPARISON ==========")
    try:
        comparison = calculate_fair_comparison(
            stores, all_results, "KPI006", BUSINESS_DATE
        )
        for store_id, result in comparison.items():
            print(f"{store_id}: {result['comparison_index']}")
    except InsufficientStoresError as error:
        print(f"Comparison unavailable: {error}")

    # Demonstrate KPI formula versioning without changing the main catalogue.
    revised_catalogue = list(KPI_CATALOGUE)
    new_definition = create_restatement(
        revised_catalogue,
        "KPI001",
        "100 * transactions / footfall",
        date(2026, 12, 4),
    )
    print(
        f"\nRestatement created: {new_definition.kpi_id}, "
        f"version {new_definition.version}"
    )

    # Show the existing CLI dashboard.
    print("\n========== DASHBOARD ==========")
    display_dashboard(BUSINESS_DATE)


if __name__ == "__main__":
    main()
