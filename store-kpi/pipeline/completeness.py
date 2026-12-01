from typing import Dict, List
from .models import Store, StoreDailyInput


def evaluate_record_completeness(record: StoreDailyInput) -> Dict[str, str]:
    pos_ok = record.net_sales is not None and record.transactions is not None
    footfall_ok = record.footfall is not None
    labour_ok = record.labour_cost is not None
    stock_ok = (
        record.shrink_value is not None
        and record.active_skus is not None
        and record.in_stock_skus is not None
    )

    flags = {
        "pos": "OK" if pos_ok else "MISSING",
        "footfall": "OK" if footfall_ok else "MISSING",
        "labour": "OK" if labour_ok else "MISSING",
        "stock": "OK" if stock_ok else "MISSING",
    }
    record.completeness_flags = flags
    return flags


def check_batch_completeness(
    active_stores: List[Store],
    loaded_records: List[StoreDailyInput],
) -> Dict[str, object]:
    loaded_by_store = {r.store_id: r for r in loaded_records}
    missing_store_ids: List[str] = []
    partial_store_ids: List[str] = []
    complete_count = 0

    for store in active_stores:
        rec = loaded_by_store.get(store.store_id)
        if rec is None:
            missing_store_ids.append(store.store_id)
            continue

        flags = evaluate_record_completeness(rec)
        if all(status == "OK" for status in flags.values()):
            complete_count += 1
        else:
            partial_store_ids.append(store.store_id)

    return {
        "expected_stores": len(active_stores),
        "received_stores": len(loaded_records),
        "complete_stores": complete_count,
        "partial_stores": partial_store_ids,
        "missing_stores": missing_store_ids,
        "is_healthy": len(missing_store_ids) == 0 and len(partial_store_ids) == 0,
    }