from datetime import date, datetime, timedelta

from catalogue.kpi_catalogue import KPI_CATALOGUE
from pipeline.load import load_daily_inputs, load_stores
from metrics.compute import compute_store_kpis


STORE_ID = "S001"


def display_dashboard(business_date = None):

    stores = load_stores()
    store = next(s for s in stores if s.store_id == STORE_ID)

    definitions = KPI_CATALOGUE
    yesterday = business_date or (date.today() - timedelta(days=1))

    trend = {}
    yesterday_results = []

    # Compute KPIs for the last 7 days
    for i in range(6, -1, -1):

        business_date = yesterday - timedelta(days=i)
        daily_inputs = load_daily_inputs(business_date)

        for daily_input in daily_inputs:

            if daily_input.store_id != STORE_ID:
                continue

            results = compute_store_kpis(
                daily_input, store, definitions, datetime.now()
            )

            for result in results:
                value = result.value if result.value is not None else "Missing"

                trend.setdefault(result.kpi_id, []).append(value)

                if business_date == yesterday:
                    yesterday_results.append(result)

    # Display yesterday's KPIs
    print("\n========== STORE KPI DASHBOARD ==========")
    print(f"Store: {STORE_ID}")
    print(f"Date : {yesterday}")

    print("\nYESTERDAY'S KPIs")
    print("-" * 50)

    for result in yesterday_results:

        definition = next(
            d for d in definitions if d.kpi_id == result.kpi_id
        )

        value = result.value if result.value is not None else "Missing"
        status = "Missing" if result.status == "no_data" else result.status

        print(
            f"{definition.name:<25}"
            f"{str(value):<12}"
            f"{status}"
        )

    # Display seven-day trend
    print("\nSEVEN-DAY KPI TREND")
    print("-" * 50)

    for kpi_id, values in trend.items():

        definition = next(
            d for d in definitions if d.kpi_id == kpi_id
        )

        print(f"{definition.name:<25} {values}")

    # Display three worst KPIs
    print("\nTHREE WORST KPIs")
    print("-" * 50)

    priority = {"off_track": 3, "watch": 2, "on_track": 1}

    worst = sorted(
        [r for r in yesterday_results if r.status != "no_data"],
        key=lambda r: priority.get(r.status, 0),
        reverse=True
    )

    for result in worst[:3]:
        definition = next(
            d for d in definitions if d.kpi_id == result.kpi_id
        )
        print(f"{definition.name:<25} {result.status}")

    print("\n==========================================")


if __name__ == "__main__":
    display_dashboard()