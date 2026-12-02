import csv
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence
from zoneinfo import ZoneInfo

from config import settings
from .completeness import BatchAudit, audit_daily_batch, tag_completeness
from .models import Store, StoreDailyInput


@dataclass(frozen=True)
class IngestionOutcome:
    business_date: date
    executed_at: datetime
    records: List[StoreDailyInput]
    audit: BatchAudit


def resolve_trading_date(clock: Optional[datetime] = None) -> date:
    ist = ZoneInfo(settings.TIMEZONE)
    current = clock.astimezone(ist) if clock else datetime.now(ist)
    return (current - timedelta(days=1)).date()


def _to_number(raw: object, cast):
    if raw in (None, "", "NULL", "null", "NaN"):
        return None
    return cast(float(str(raw).strip()))


def load_source_rows(filepath: Path) -> List[Dict[str, object]]:
    if not filepath.exists():
        return []
    if filepath.suffix.lower() == ".json":
        payload = json.loads(filepath.read_text(encoding="utf-8"))
        return [dict(item) for item in payload] if isinstance(payload, list) else []
    with filepath.open("r", encoding="utf-8", newline="") as handle:
        return [
            {str(k): v for k, v in row.items() if k is not None}
            for row in csv.DictReader(handle)
        ]


def assemble_store_inputs(
    business_date: date,
    pos_feed: Iterable[Dict[str, object]],
    footfall_feed: Iterable[Dict[str, object]],
    labour_feed: Iterable[Dict[str, object]],
    stock_feed: Iterable[Dict[str, object]],
) -> List[StoreDailyInput]:
    date_tag = business_date.isoformat()
    buckets: Dict[str, dict] = {}

    def bucket(sid: str) -> dict:
        return buckets.setdefault(sid, {"store_id": sid, "business_date": business_date})

    for row in pos_feed:
        if str(row.get("business_date")) == date_tag:
            b = bucket(str(row["store_id"]))
            b["net_sales"] = _to_number(row.get("net_sales"), float)
            b["transactions"] = _to_number(row.get("transactions"), int)

    for row in footfall_feed:
        if str(row.get("business_date")) == date_tag:
            b = bucket(str(row["store_id"]))
            b["footfall"] = _to_number(row.get("footfall"), int)

    for row in labour_feed:
        if str(row.get("business_date")) == date_tag:
            b = bucket(str(row["store_id"]))
            cost = _to_number(row.get("labour_cost"), float)
            if cost is None:
                hrs = _to_number(row.get("labour_hours"), float)
                rate = _to_number(row.get("hourly_rate"), float)
                cost = round(hrs * rate, 4) if (hrs is not None and rate is not None) else None
            b["labour_cost"] = cost

    for row in stock_feed:
        if str(row.get("business_date")) == date_tag:
            b = bucket(str(row["store_id"]))
            b["shrink_value"] = _to_number(row.get("shrink_value"), float)
            b["active_skus"] = _to_number(row.get("active_skus"), int)
            b["in_stock_skus"] = _to_number(row.get("in_stock_skus"), int)

    assembled = [tag_completeness(StoreDailyInput(**fields)) for fields in buckets.values()]
    return sorted(assembled, key=lambda rec: rec.store_id)


def execute_pipeline(
    stores: Sequence[Store],
    pos_feed: Iterable[Dict[str, object]],
    footfall_feed: Iterable[Dict[str, object]],
    labour_feed: Iterable[Dict[str, object]],
    stock_feed: Iterable[Dict[str, object]],
    business_date: Optional[date] = None,
) -> IngestionOutcome:
    ist = ZoneInfo(settings.TIMEZONE)
    run_ts = datetime.now(ist)
    target_day = business_date or resolve_trading_date(run_ts)

    eligible_stores = [s for s in stores if s.is_open_on(target_day)]
    records = assemble_store_inputs(
        business_date=target_day,
        pos_feed=pos_feed,
        footfall_feed=footfall_feed,
        labour_feed=labour_feed,
        stock_feed=stock_feed,
    )
    audit = audit_daily_batch(eligible_stores, records)
    return IngestionOutcome(
        business_date=target_day,
        executed_at=run_ts,
        records=records,
        audit=audit,
    )