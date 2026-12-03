from datetime import date, datetime, timezone
from itertools import product
from typing import Dict, Iterable, List, Optional, Sequence

from catalogue.catalogue import KPICatalogue
from catalogue.models import KPIDefinition
from pipeline.load import resolve_trading_date
from pipeline.models import Store, StoreDailyInput
from .models import KPIValue


def assert_completed_business_day(
    business_date: date,
    reference_clock: Optional[datetime] = None,
) -> None:
    latest_closed = resolve_trading_date(reference_clock)
    if business_date > latest_closed:
        raise ValueError(
            f"R-01 violation: business_date {business_date} is not yet a completed "
            f"business day (latest completed: {latest_closed})."
        )


def _extract_operand(
    field_name: str,
    daily_input: StoreDailyInput,
    store: Store,
    business_date: date,
) -> Optional[float]:
    if hasattr(daily_input, field_name):
        val = getattr(daily_input, field_name)
        return None if val is None else float(val)

    if hasattr(store, field_name):
        if not store.is_open_on(business_date):
            raise ValueError(
                f"R-04 violation: store '{store.store_id}' was not effective on {business_date}."
            )
        val = getattr(store, field_name)
        return None if val is None else float(val)

    raise KeyError(f"Unmapped source attribute '{field_name}'.")


def evaluate_kpi(
    definition: KPIDefinition,
    store: Store,
    business_date: date,
    daily_input: Optional[StoreDailyInput],
    timestamp: Optional[datetime] = None,
    decimals: int = 4,
    reference_clock: Optional[datetime] = None,
) -> KPIValue:
    assert_completed_business_day(business_date, reference_clock)

    if not definition.covers_date(business_date):
        raise ValueError(f"{definition.kpi_id} v{definition.version} inactive on {business_date}.")

    if not store.is_open_on(business_date):
        raise ValueError(f"R-04 violation: store '{store.store_id}' not open on {business_date}.")

    ts = timestamp or datetime.now(timezone.utc)
    if daily_input is None:
        return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, None, "INCOMPLETE", ts)

    num = _extract_operand(definition.numerator_source, daily_input, store, business_date)
    if num is None:
        return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, None, "INCOMPLETE", ts)

    if definition.denominator_source is None:
        return KPIValue(store.store_id, business_date, definition.kpi_id, definition.version, round(num, decimals), "NO_TARGET", ts)

    den = _extract_operand(definition.denominator_source, daily_input, store, business_date)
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
    reference_clock: Optional[datetime] = None,
) -> List[KPIValue]:
    assert_completed_business_day(business_date, reference_clock)

    ts = timestamp or datetime.now(timezone.utc)
    open_stores = sorted((s for s in stores if s.is_open_on(business_date)), key=lambda s: s.store_id)
    definitions = catalogue.active_definitions(business_date)
    input_map: Dict[str, StoreDailyInput] = {
        rec.store_id: rec for rec in daily_inputs if rec.business_date == business_date
    }

    return [
        evaluate_kpi(
            defn,
            store,
            business_date,
            input_map.get(store.store_id),
            ts,
            decimals,
            reference_clock=reference_clock,
        )
        for store, defn in product(open_stores, definitions)
    ]