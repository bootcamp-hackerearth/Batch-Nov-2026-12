from datetime import date, datetime, timezone
from itertools import product
from typing import Dict, Iterable, List, Optional, Sequence

from catalogue.catalogue import KPICatalogue
from catalogue.models import KPIDefinition
from pipeline.models import Store, StoreDailyInput
from metrics.models import KPIValue


def _extract_operand(
    field_name: str,
    daily_input: StoreDailyInput,
    store: Store,
) -> Optional[float]:
    for source in (daily_input, store):
        if hasattr(source, field_name):
            val = getattr(source, field_name)
            return None if val is None else float(val)
    raise KeyError(f"Unmapped source attribute '{field_name}'.")


def evaluate_kpi(
    definition: KPIDefinition,
    store: Store,
    business_date: date,
    daily_input: Optional[StoreDailyInput],
    timestamp: Optional[datetime] = None,
    decimals: int = 4,
) -> KPIValue:
    if not definition.covers_date(business_date):
        raise ValueError(f"{definition.kpi_id} v{definition.version} inactive on {business_date}.")

    ts = timestamp or datetime.now(timezone.utc)
    if daily_input is None:
        return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, None, "INCOMPLETE", ts)

    num = _extract_operand(definition.numerator_source, daily_input, store)
    if num is None:
        return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, None, "INCOMPLETE", ts)

    if definition.denominator_source is None:
        return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, round(num, decimals), "NO_TARGET", ts)

    den = _extract_operand(definition.denominator_source, daily_input, store)
    if den is None or den == 0.0:
        return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, None, "INCOMPLETE", ts)

    scale = 100.0 if definition.unit == "%" else 1.0
    result = round((num / den) * scale, decimals)
    return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, result, "NO_TARGET", ts)


def run_kpi_computation(
    business_date: date,
    stores: Sequence[Store],
    daily_inputs: Iterable[StoreDailyInput],
    catalogue: KPICatalogue,
    timestamp: Optional[datetime] = None,
    decimals: int = 4,
) -> List[KPIValue]:
    ts = timestamp or datetime.now(timezone.utc)
    open_stores = sorted((s for s in stores if s.is_open_on(business_date)), key=lambda s: s.store_id)
    definitions = catalogue.active_definitions(business_date)
    input_map: Dict[str, StoreDailyInput] = {
        rec.store_id: rec for rec in daily_inputs if rec.business_date == business_date
    }

    return [
        evaluate_kpi(defn, store, business_date, input_map.get(store.store_id), ts, decimals)
        for store, defn in product(open_stores, definitions)
    ]