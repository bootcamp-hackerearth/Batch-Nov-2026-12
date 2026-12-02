from dataclasses import dataclass, replace
from typing import Dict, List, Sequence
from .models import Store, StoreDailyInput


FEED_REQUIREMENTS: Dict[str, tuple] = {
    "pos": ("net_sales", "transactions"),
    "footfall": ("footfall",),
    "labour": ("labour_cost",),
    "stock": ("shrink_value", "active_skus", "in_stock_skus"),
}


@dataclass(frozen=True)
class BatchAudit:
    expected_count: int
    loaded_count: int
    complete_stores: List[str]
    incomplete_stores: List[str]
    missing_stores: List[str]

    @property
    def passed(self) -> bool:
        return not self.incomplete_stores and not self.missing_stores


def tag_completeness(record: StoreDailyInput) -> StoreDailyInput:
    flags = {
        feed: (
            "OK"
            if all(getattr(record, col) is not None for col in cols)
            else "MISSING"
        )
        for feed, cols in FEED_REQUIREMENTS.items()
    }
    return replace(record, completeness_flags=flags)


def audit_daily_batch(
    stores: Sequence[Store],
    records: Sequence[StoreDailyInput],
) -> BatchAudit:
    by_store = {r.store_id: r for r in records}
    complete, incomplete, missing = [], [], []

    for store in sorted(stores, key=lambda s: s.store_id):
        rec = by_store.get(store.store_id)
        if rec is None:
            missing.append(store.store_id)
        elif all(status == "OK" for status in rec.completeness_flags.values()) and rec.completeness_flags:
            complete.append(store.store_id)
        else:
            incomplete.append(store.store_id)

    return BatchAudit(
        expected_count=len(stores),
        loaded_count=len(records),
        complete_stores=complete,
        incomplete_stores=incomplete,
        missing_stores=missing,
    )