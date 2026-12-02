from datetime import date
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from catalogue.catalogue import KPICatalogue
from catalogue.models import KPIDefinition
from config import settings
from pipeline.models import Store
from .models import KPIValue, Target


class TargetRegistry:
    def __init__(self, targets: Optional[Iterable[Target]] = None) -> None:
        self._targets: Dict[Tuple[str, str, str], Target] = {}
        if targets:
            for target in targets:
                self.add(target)

    def add(self, target: Target) -> None:
        key = (target.format, target.month, target.kpi_id)
        self._targets[key] = target

    def get_target(
        self,
        store_format: str,
        business_date: date,
        kpi_id: str,
    ) -> Optional[Target]:
        key = (store_format, business_date.strftime("%Y-%m"), kpi_id)
        return self._targets.get(key)


def calculate_attainment_pct(
    actual_value: float,
    target_value: float,
    higher_is_better: bool = True,
) -> Optional[float]:
    if higher_is_better:
        if target_value == 0.0:
            return None
        return (actual_value / target_value) * 100.0

    # Lower-is-better KPIs (e.g., Labour Cost %, Shrinkage %)
    if actual_value == 0.0:
        return 100.0 if target_value == 0.0 else None
    return (target_value / actual_value) * 100.0


def classify_kpi_status(
    actual_value: Optional[float],
    target_value: Optional[float],
    higher_is_better: bool = True,
    on_track_pct: Optional[float] = None,
    watch_pct: Optional[float] = None,
) -> str:
    if actual_value is None:
        return "INCOMPLETE"
    if target_value is None:
        return "NO_TARGET"

    on_track_threshold = settings.ON_TRACK_PCT if on_track_pct is None else on_track_pct
    watch_threshold = settings.WATCH_PCT if watch_pct is None else watch_pct

    attainment = calculate_attainment_pct(actual_value, target_value, higher_is_better)
    if attainment is None:
        return "NO_TARGET"

    if attainment >= on_track_threshold:
        return "ON_TRACK"
    if attainment >= watch_threshold:
        return "WATCH"
    return "OFF_TRACK"


def evaluate_kpi_status(
    kpi_value: KPIValue,
    store: Store,
    target_registry: TargetRegistry,
    definition: KPIDefinition,
    on_track_pct: Optional[float] = None,
    watch_pct: Optional[float] = None,
) -> KPIValue:
    if kpi_value.value is None:
        kpi_value.status = "INCOMPLETE"
        return kpi_value

    target = target_registry.get_target(
        store_format=store.format,
        business_date=kpi_value.business_date,
        kpi_id=kpi_value.kpi_id,
    )
    target_val = target.target_value if target is not None else None

    kpi_value.status = classify_kpi_status(
        actual_value=kpi_value.value,
        target_value=target_val,
        higher_is_better=definition.higher_is_better,
        on_track_pct=on_track_pct,
        watch_pct=watch_pct,
    )
    return kpi_value


def evaluate_batch_statuses(
    kpi_values: Sequence[KPIValue],
    stores_by_id: Dict[str, Store],
    target_registry: TargetRegistry,
    catalogue: KPICatalogue,
    on_track_pct: Optional[float] = None,
    watch_pct: Optional[float] = None,
) -> List[KPIValue]:
    for kv in kpi_values:
        store = stores_by_id.get(kv.store_id)
        if store is None:
            raise KeyError(f"Unknown store_id '{kv.store_id}' in stores_by_id.")

        definition = catalogue.get_kpi(kv.kpi_id, kv.business_date)
        if definition is None:
            raise KeyError(
                f"No active definition for '{kv.kpi_id}' on {kv.business_date}."
            )

        evaluate_kpi_status(
            kpi_value=kv,
            store=store,
            target_registry=target_registry,
            definition=definition,
            on_track_pct=on_track_pct,
            watch_pct=watch_pct,
        )

    return list(kpi_values)