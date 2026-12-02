from datetime import date, datetime, timezone
from typing import Dict, Iterable, List, Optional, Sequence

from catalogue.catalogue import KPICatalogue
from catalogue.models import KPIDefinition
from pipeline.models import Store, StoreDailyInput
from .models import KPIValue


def _resolve_source_value(
    source_name: str,
    daily_input: StoreDailyInput,
    store: Optional[Store] = None,
) -> Optional[float]:
    if hasattr(daily_input, source_name):
        raw = getattr(daily_input, source_name)
        return None if raw is None else float(raw)

    if store is not None and hasattr(store, source_name):
        raw = getattr(store, source_name)
        return None if raw is None else float(raw)

    raise KeyError(f"Unknown metric source field: '{source_name}'.")


def compute_kpi_for_store(
    definition: KPIDefinition,
    store: Store,
    business_date: date,
    daily_input: Optional[StoreDailyInput],
    computed_at: Optional[datetime] = None,
    precision: int = 4,
) -> KPIValue:
    if not definition.is_effective_on(business_date):
        raise ValueError(
            f"KPI '{definition.kpi_id}' v{definition.version} is not in effect on {business_date}."
        )

    ts = computed_at or datetime.now(timezone.utc)

    # No daily input row received for this store-date -> flag INCOMPLETE
    if daily_input is None:
        return KPIValue(
            store_id=store.store_id,
            business_date=business_date,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            value=None,
            status="INCOMPLETE",
            computed_at=ts,
        )

    if daily_input.store_id != store.store_id or daily_input.business_date != business_date:
        raise ValueError(
            f"Input mismatch: expected ({store.store_id}, {business_date}), "
            f"got ({daily_input.store_id}, {daily_input.business_date})."
        )

    numerator = _resolve_source_value(definition.numerator_source, daily_input, store)
    if numerator is None:
        return KPIValue(
            store_id=store.store_id,
            business_date=business_date,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            value=None,
            status="INCOMPLETE",
            computed_at=ts,
        )

    if definition.denominator_source is None:
        return KPIValue(
            store_id=store.store_id,
            business_date=business_date,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            value=round(numerator, precision),
            status="NO_TARGET",
            computed_at=ts,
        )

    denominator = _resolve_source_value(definition.denominator_source, daily_input, store)
    if denominator is None or denominator == 0.0:
        return KPIValue(
            store_id=store.store_id,
            business_date=business_date,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            value=None,
            status="INCOMPLETE",
            computed_at=ts,
        )

    ratio = numerator / denominator
    if definition.unit == "%":
        ratio *= 100.0

    return KPIValue(
        store_id=store.store_id,
        business_date=business_date,
        kpi_id=definition.kpi_id,
        kpi_version=definition.version,
        value=round(ratio, precision),
        status="NO_TARGET",
        computed_at=ts,
    )


def compute_metrics_for_date(
    business_date: date,
    stores: Sequence[Store],
    daily_inputs: Iterable[StoreDailyInput],
    catalogue: KPICatalogue,
    computed_at: Optional[datetime] = None,
    precision: int = 4,
) -> List[KPIValue]:
    ts = computed_at or datetime.now(timezone.utc)
    active_kpis = catalogue.get_active(business_date)

    inputs_by_store: Dict[str, StoreDailyInput] = {
        rec.store_id: rec
        for rec in daily_inputs
        if rec.business_date == business_date
    }

    results: List[KPIValue] = []
    for store in sorted(stores, key=lambda s: s.store_id):
        if not store.is_open_on(business_date):
            continue

        store_input = inputs_by_store.get(store.store_id)
        for definition in active_kpis:
            results.append(
                compute_kpi_for_store(
                    definition=definition,
                    store=store,
                    business_date=business_date,
                    daily_input=store_input,
                    computed_at=ts,
                    precision=precision,
                )
            )

    return results