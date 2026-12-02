from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import median
from typing import Dict, List, Optional, Sequence

from config import settings
from metrics.models import KPIValue
from pipeline.models import Store


@dataclass(frozen=True)
class FairComparisonRow:
    store_id: str
    region: str
    format: str
    selling_area_sqft: float
    business_date: date
    kpi_id: str
    raw_value: Optional[float]
    format_median: Optional[float]
    format_peer_count: int
    fair_index: Optional[float]
    status: str
    adjustment_note: str

    def to_dict(self) -> dict:
        return {
            "store_id": self.store_id,
            "region": self.region,
            "format": self.format,
            "selling_area_sqft": self.selling_area_sqft,
            "business_date": self.business_date.isoformat(),
            "kpi_id": self.kpi_id,
            "raw_value": self.raw_value,
            "format_median": self.format_median,
            "format_peer_count": self.format_peer_count,
            "fair_index": self.fair_index,
            "status": self.status,
            "adjustment_note": self.adjustment_note,
        }


def compute_fair_comparison(
    kpi_values: Sequence[KPIValue],
    stores: Sequence[Store],
    kpi_id: str = "SALES_PER_SQFT",
    business_date: Optional[date] = None,
    min_format_stores: Optional[int] = None,
    precision: int = 2,
) -> List[FairComparisonRow]:
    min_peers = settings.MIN_FORMAT_STORES if min_format_stores is None else min_format_stores
    stores_by_id: Dict[str, Store] = {s.store_id: s for s in stores}

    filtered = [
        kv for kv in kpi_values
        if kv.kpi_id == kpi_id and (business_date is None or kv.business_date == business_date)
    ]

    # Group valid numeric values by (business_date, format) for median benchmark calculation
    valid_by_date_format: Dict[tuple, List[float]] = defaultdict(list)
    for kv in filtered:
        store = stores_by_id.get(kv.store_id)
        if store is None:
            raise KeyError(f"Unknown store_id '{kv.store_id}' in stores.")
        if kv.value is not None:
            valid_by_date_format[(kv.business_date, store.format)].append(kv.value)

    medians: Dict[tuple, Optional[float]] = {}
    peer_counts: Dict[tuple, int] = {}
    for key, vals in valid_by_date_format.items():
        peer_counts[key] = len(vals)
        medians[key] = float(median(vals)) if len(vals) >= min_peers else None

    rows: List[FairComparisonRow] = []
    for kv in sorted(filtered, key=lambda x: (x.business_date, x.store_id)):
        store = stores_by_id[kv.store_id]
        key = (kv.business_date, store.format)
        fmt_median = medians.get(key)
        peer_count = peer_counts.get(key, 0)

        if kv.value is None:
            rows.append(
                FairComparisonRow(
                    store_id=store.store_id,
                    region=store.region,
                    format=store.format,
                    selling_area_sqft=store.selling_area_sqft,
                    business_date=kv.business_date,
                    kpi_id=kpi_id,
                    raw_value=None,
                    format_median=round(fmt_median, 4) if fmt_median is not None else None,
                    format_peer_count=peer_count,
                    fair_index=None,
                    status="INCOMPLETE",
                    adjustment_note="Store KPI value is missing; excluded from index.",
                )
            )
            continue

        if fmt_median is None:
            rows.append(
                FairComparisonRow(
                    store_id=store.store_id,
                    region=store.region,
                    format=store.format,
                    selling_area_sqft=store.selling_area_sqft,
                    business_date=kv.business_date,
                    kpi_id=kpi_id,
                    raw_value=kv.value,
                    format_median=None,
                    format_peer_count=peer_count,
                    fair_index=None,
                    status="INSUFFICIENT_PEERS",
                    adjustment_note=(
                        f"Only {peer_count} reporting stores in '{store.format}' "
                        f"(minimum required: {min_peers})."
                    ),
                )
            )
            continue

        if fmt_median == 0.0:
            rows.append(
                FairComparisonRow(
                    store_id=store.store_id,
                    region=store.region,
                    format=store.format,
                    selling_area_sqft=store.selling_area_sqft,
                    business_date=kv.business_date,
                    kpi_id=kpi_id,
                    raw_value=kv.value,
                    format_median=0.0,
                    format_peer_count=peer_count,
                    fair_index=None,
                    status="ZERO_BENCHMARK",
                    adjustment_note=f"Format median for '{store.format}' is 0; index undefined.",
                )
            )
            continue

        index_val = round((kv.value / fmt_median) * 100.0, precision)
        rows.append(
            FairComparisonRow(
                store_id=store.store_id,
                region=store.region,
                format=store.format,
                selling_area_sqft=store.selling_area_sqft,
                business_date=kv.business_date,
                kpi_id=kpi_id,
                raw_value=kv.value,
                format_median=round(fmt_median, 4),
                format_peer_count=peer_count,
                fair_index=index_val,
                status="COMPARED",
                adjustment_note=(
                    f"Normalized by selling area ({store.selling_area_sqft} sqft) and "
                    f"indexed against '{store.format}' median (n={peer_count}, 100 = format median)."
                ),
            )
        )

    # Sort compared stores highest index first within each date, incomplete rows last
    return sorted(
        rows,
        key=lambda r: (
            r.business_date,
            r.fair_index is None,
            -(r.fair_index or 0.0),
            r.store_id,
        ),
    )