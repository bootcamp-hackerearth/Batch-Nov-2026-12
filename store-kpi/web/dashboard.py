from datetime import date, timedelta

from catalogue.kpi_catalogue import KPI_CATALOGUE
from metrics.status import calculate_attainment, get_target_status


def build_store_dashboard(store, kpi_values, targets, today=None):
    if today is None:
        today = date.today()

    yesterday = today - timedelta(days=1)
    month = yesterday.replace(day=1)

    definitions = {
        definition.kpi_id: definition
        for definition in KPI_CATALOGUE
    }

    # Find targets applicable to this store's format and month
    applicable_targets = {
        target.kpi_id: target.target_value
        for target in targets
        if target.format == store.format and target.month == month
    }

    # Keep KPI records belonging to this store
    store_values = [
        item for item in kpi_values
        if item.store_id == store.store_id
    ]

    # Find the KPI values for yesterday
    yesterday_values = {
        item.kpi_id: item
        for item in store_values
        if item.business_date == yesterday
    }

    kpi_summary = []
    worst_kpis = []

    for kpi_id, definition in definitions.items():
        record = yesterday_values.get(kpi_id)
        value = record.value if record else None
        target = applicable_targets.get(kpi_id)

        attainment = calculate_attainment(
            value,
            target,
            definition.higher_is_better
        )

        status = get_target_status(attainment)

        kpi_summary.append({
            "kpi_id": kpi_id,
            "name": definition.name,
            "value": value,
            "unit": definition.unit,
            "target": target,
            "attainment": attainment,
            "status": status
        })

        # Missing KPIs cannot be ranked by performance
        if attainment is not None:
            worst_kpis.append({
                "kpi_id": kpi_id,
                "name": definition.name,
                "value": value,
                "target": target,
                "attainment": attainment,
                "status": status
            })

    # Lowest attainment represents the worst performance
    worst_kpis.sort(key=lambda item: item["attainment"])

    # Prepare the previous seven business dates
    seven_day_trends = {}

    for kpi_id, definition in definitions.items():
        trend = []

        for days_ago in range(6, -1, -1):
            trend_date = yesterday - timedelta(days=days_ago)

            matching_record = next(
                (
                    item for item in store_values
                    if item.kpi_id == kpi_id
                    and item.business_date == trend_date
                ),
                None
            )

            trend.append({
                "date": trend_date,
                "value": (
                    matching_record.value
                    if matching_record else None
                )
            })

        seven_day_trends[kpi_id] = trend

    return {
        "store_id": store.store_id,
        "business_date": yesterday,
        "kpis": kpi_summary,
        "seven_day_trends": seven_day_trends,
        "three_worst_kpis": worst_kpis[:3]
    }
