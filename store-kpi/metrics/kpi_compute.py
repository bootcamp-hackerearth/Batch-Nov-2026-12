from datetime import date, datetime, timezone
from catalogue.kpi_catalogue import KPI_CATALOGUE, get_kpi_definition
from pipeline.kpi_value import KPIValue


def compute_kpi_value(numerator, denominator, multiplier=1):
    if numerator is None or denominator is None:
        return None
    if denominator == 0:
        return None
    return (numerator / denominator) * multiplier


def compute_store_kpis(daily_input, store):

    if daily_input.business_date >= date.today():
        raise ValueError("Cannot compute KPIs for an uncompleted business day")

    results = []

    required_sources = {
        "CONV": ["pos", "footfall"],
        "ATV": ["pos"],
        "LABOUR": ["pos", "labour"],
        "SHRINK": ["pos"],
        "STOCK": ["stock"],
        "SALES_SQFT": ["pos"]
    }

    for kpi_id in ["CONV", "ATV", "LABOUR", "SHRINK", "STOCK", "SALES_SQFT"]:
        definition = get_kpi_definition(
            kpi_id,
            daily_input.business_date
        )

        if definition is None:
            continue

        sources_complete = all(
            daily_input.completeness_flags.get(source) is True
            for source in required_sources[kpi_id]
        )

        if not sources_complete:
            value = None
        else:
            numerator = getattr(daily_input, definition.numerator_source, None)

            if definition.denominator_source == "selling_area_sqft":
                denominator = store.get_selling_area(daily_input.business_date)
            else:
                denominator = getattr(daily_input, definition.denominator_source, None)

            multiplier = 100 if definition.kpi_id in ("LABOUR", "SHRINK") else 1

            value = compute_kpi_value(numerator, denominator, multiplier)

        status = "missing" if value is None else "computed"

        results.append(
            KPIValue(
                store_id=daily_input.store_id,
                business_date=daily_input.business_date,
                kpi_id=definition.kpi_id,
                kpi_version=definition.version,
                value=value,
                status=status,
                computed_at=datetime.now(timezone.utc)
            )
        )

    return results