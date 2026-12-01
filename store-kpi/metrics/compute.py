from datetime import datetime, timezone
from typing import Dict, List, Optional, Sequence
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


def compute_single_kpi(
    definition: KPIDefinition,
    daily_input: StoreDailyInput,
    store: Optional[Store] = None,
    computed_at: Optional[datetime] = None,
    precision: int = 4,
) -> KPIValue:
    if store is not None and store.store_id != daily_input.store_id:
        raise ValueError(
            f"Store mismatch: store.store_id='{store.store_id}' != "
            f"daily_input.store_id='{daily_input.store_id}'."
        )

    ts = computed_at or datetime.now(timezone.utc)
    numerator = _resolve_source_value(definition.numerator_source, daily_input, store)

    # Missing numerator feed -> flag incomplete, never coerce to 0
    if numerator is None:
        return KPIValue(
            store_id=daily_input.store_id,
            business_date=daily_input.business_date,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            value=None,
            status="INCOMPLETE",
            computed_at=ts,
        )

    if definition.denominator_source is None:
        return KPIValue(
            store_id=daily_input.store_id,
            business_date=daily_input.business_date,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            value=round(numerator, precision),
            status="NO_TARGET",
            computed_at=ts,
        )

    denominator = _resolve_source_value(definition.denominator_source, daily_input, store)

    # Missing denominator or zero denominator -> flag incomplete safely
    if denominator is None or denominator == 0.0:
        return KPIValue(
            store_id=daily_input.store_id,
            business_date=daily_input.business_date,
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
        store_id=daily_input.store_id,
        business_date=daily_input.business_date,
        kpi_id=definition.kpi_id,
        kpi_version=definition.version,
        value=round(ratio, precision),
        status="NO_TARGET",
        computed_at=ts,
    )


def compute_store_day_kpis(
    daily_input: StoreDailyInput,
    catalogue: KPICatalogue,
    store: Optional[Store] = None,
    computed_at: Optional[datetime] = None,
    precision: int = 4,
) -> List[KPIValue]:
    ts = computed_at or datetime.now(timezone.utc)
    active_definitions: Sequence[KPIDefinition] = catalogue.get_active(
        daily_input.business_date
    )
    return [
        compute_single_kpi(
            definition=defn,
            daily_input=daily_input,
            store=store,
            computed_at=ts,
            precision=precision,
        )
        for defn in active_definitions
    ]


def compute_batch_kpis(
    daily_inputs: Sequence[StoreDailyInput],
    catalogue: KPICatalogue,
    stores_by_id: Optional[Dict[str, Store]] = None,
    computed_at: Optional[datetime] = None,
    precision: int = 4,
) -> List[KPIValue]:
    ts = computed_at or datetime.now(timezone.utc)
    store_lookup = stores_by_id or {}
    results: List[KPIValue] = []

    for record in daily_inputs:
        store = store_lookup.get(record.store_id)
        results.extend(
            compute_store_day_kpis(
                daily_input=record,
                catalogue=catalogue,
                store=store,
                computed_at=ts,
                precision=precision,
            )
        )
    return results