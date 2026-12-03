from dataclasses import replace
from datetime import date
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from catalogue.catalogue import KPICatalogue
from config import settings
from pipeline.models import Store
from .models import KPIValue, Target


class TargetBook:
    def __init__(self, entries: Optional[Iterable[Target]] = None) -> None:
        self._index: Dict[Tuple[str, str, str], Target] = {
            (t.format, t.month, t.kpi_id): t for t in (entries or ())
        }

    def put(self, target: Target) -> None:
        self._index[(target.format, target.month, target.kpi_id)] = target

    def lookup(self, store_format: str, business_date: date, kpi_id: str) -> Optional[Target]:
        return self._index.get((store_format, business_date.strftime("%Y-%m"), kpi_id))


def attainment_ratio(actual: float, target: float, higher_is_better: bool) -> Optional[float]:
    if higher_is_better:
        return None if target == 0.0 else (actual / target) * 100.0
    if actual == 0.0:
        return 100.0 if target == 0.0 else None
    return (target / actual) * 100.0


def score_status(
    actual: Optional[float],
    target: Optional[float],
    higher_is_better: bool = True,
    on_track_pct: Optional[float] = None,
    watch_pct: Optional[float] = None,
) -> str:
    if actual is None:
        return "INCOMPLETE"
    if target is None:
        return "NO_TARGET"

    pct = attainment_ratio(actual, target, higher_is_better)
    if pct is None:
        return "NO_TARGET"

    green_cutoff = float(getattr(settings, "ON_TRACK_PCT", 98.0)) if on_track_pct is None else on_track_pct
    amber_cutoff = float(getattr(settings, "WATCH_PCT", 90.0)) if watch_pct is None else watch_pct

    if pct >= green_cutoff:
        return "ON_TRACK"
    if pct >= amber_cutoff:
        return "WATCH"
    return "OFF_TRACK"


def apply_targets(
    values: Sequence[KPIValue],
    stores: Sequence[Store],
    target_book: TargetBook,
    catalogue: KPICatalogue,
    on_track_pct: Optional[float] = None,
    watch_pct: Optional[float] = None,
) -> List[KPIValue]:
    store_map = {s.store_id: s for s in stores}
    scored: List[KPIValue] = []

    for item in values:
        store = store_map[item.store_id]
        defn = catalogue.resolve_for_date(item.kpi_id, item.business_date)
        if defn is None:
            raise KeyError(f"Missing definition for {item.kpi_id} on {item.business_date}.")

        target = target_book.lookup(store.format, item.business_date, item.kpi_id)
        new_status = score_status(
            actual=item.value,
            target=target.target_value if target else None,
            higher_is_better=defn.higher_is_better,
            on_track_pct=on_track_pct,
            watch_pct=watch_pct,
        )
        scored.append(replace(item, status=new_status))

    return scored