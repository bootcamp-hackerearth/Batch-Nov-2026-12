from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import median
from typing import Dict, List, Optional, Sequence, Tuple

from config import settings
from metrics.models import KPIValue
from pipeline.models import Store


@dataclass(frozen=True)
class IndexedStoreResult:
    store_id: str
    region: str
    format: str
    selling_area_sqft: float
    business_date: date
    kpi_id: str
    raw_value: Optional[float]
    format_median: Optional[float]
    peer_count: int
    fair_index: Optional[float]
    status: str
    rationale: str


def build_format_index(
    kpi_values: Sequence[KPIValue],
    stores: Sequence[Store],
    kpi_id: str = "SALES_PER_SQFT",
    target_date: Optional[date] = None,
    min_peers: Optional[int] = None,
    decimals: int = 2,
) -> List[IndexedStoreResult]:
    peer_floor = settings.MIN_FORMAT_STORES if min_peers is None else min_peers
    store_map = {s.store_id: s for s in stores}

    relevant = [
        kv for kv in kpi_values
        if kv.kpi_id == kpi_id and (target_date is None or kv.business_date == target_date)
    ]

    cohorts: Dict[Tuple[date, str], List[float]] = defaultdict(list)
    for kv in relevant:
        if kv.value is not None:
            cohorts[(kv.business_date, store_map[kv.store_id].format)].append(kv.value)

    benchmarks: Dict[Tuple[date, str], Tuple[Optional[float], int]] = {
        key: (float(median(vals)) if len(vals) >= peer_floor else None, len(vals))
        for key, vals in cohorts.items()
    }

    output: List[IndexedStoreResult] = []
    for kv in relevant:
        store = store_map[kv.store_id]
        fmt_median, count = benchmarks.get((kv.business_date, store.format), (None, 0))

        if kv.value is None:
            idx, status, note = None, "INCOMPLETE", "Missing store metric; excluded from peer median."
        elif fmt_median is None:
            idx, status, note = None, "INSUFFICIENT_PEERS", f"Peer count {count} below minimum {peer_floor}."
        elif fmt_median == 0.0:
            idx, status, note = None, "ZERO_BENCHMARK", "Format median is zero."
        else:
            idx = round((kv.value / fmt_median) * 100.0, decimals)
            status = "COMPARED"
            note = f"Indexed vs {store.format} median (n={count}, 100 = format median)."

        output.append(
            IndexedStoreResult(
                store_id=store.store_id,
                region=store.region,
                format=store.format,
                selling_area_sqft=store.selling_area_sqft,
                business_date=kv.business_date,
                kpi_id=kpi_id,
                raw_value=kv.value,
                format_median=round(fmt_median, 4) if fmt_median is not None else None,
                peer_count=count,
                fair_index=idx,
                status=status,
                rationale=note,
            )
        )

    return sorted(
        output,
        key=lambda row: (row.business_date, row.fair_index is None, -(row.fair_index or 0.0), row.store_id),
    )