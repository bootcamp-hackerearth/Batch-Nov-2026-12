from dataclasses import dataclass
from datetime import date, datetime, timezone

from catalogue.definitions import KpiCatalogue
from metrics.status import evaluate_status
from pipeline.completeness import find_missing_inputs


@dataclass
class ComputedKpi:
    store_id: str
    business_date: date
    kpi_id: str
    kpi_version: int
    value: float | None
    status: str
    computed_at: datetime


def compute_store_kpi(
    store_id: str,
    business_date: date,
    kpi_id: str,
    daily_input: dict,
    selling_area_sqft: float | int | None,
    catalogue: KpiCatalogue,
    target_value: float | None = None,
    completeness_flags: dict | None = None,
    computed_at: datetime | None = None,
) -> ComputedKpi:
    now = computed_at or datetime.now(timezone.utc)
    definition = catalogue.get_effective_definition(kpi_id, business_date)

    inputs = dict(daily_input)
    inputs["selling_area_sqft"] = selling_area_sqft

    missing = find_missing_inputs(kpi_id, inputs, completeness_flags)
    if missing:
        return ComputedKpi(
            store_id=store_id,
            business_date=business_date,
            kpi_id=kpi_id,
            kpi_version=definition.version,
            value=None,
            status="missing",
            computed_at=now,
        )

    value = definition.calculator(inputs)
    if target_value is not None:
        status = evaluate_status(
            actual=value,
            target=target_value,
            higher_is_better=definition.higher_is_better,
        )
    else:
        status = "on_track"

    return ComputedKpi(
        store_id=store_id,
        business_date=business_date,
        kpi_id=kpi_id,
        kpi_version=definition.version,
        value=value,
        status=status,
        computed_at=now,
    )