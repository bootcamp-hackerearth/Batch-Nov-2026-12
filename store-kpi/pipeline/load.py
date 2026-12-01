import csv
import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence
from zoneinfo import ZoneInfo

from config import settings
from .completeness import check_batch_completeness, evaluate_record_completeness
from .models import Store, StoreDailyInput


@dataclass
class PipelineRunReport:
    business_date: date
    started_at: datetime
    completed_at: datetime
    records: List[StoreDailyInput]
    completeness_summary: Dict[str, object] = field(default_factory=dict)


def get_previous_business_date(reference_dt: Optional[datetime] = None) -> date:
    tz = ZoneInfo(settings.TIMEZONE)
    now_ist = reference_dt.astimezone(tz) if reference_dt else datetime.now(tz)
    return (now_ist - timedelta(days=1)).date()


def _parse_int(raw: object) -> Optional[int]:
    if raw in (None, "", "NULL", "null", "NaN"):
        return None
    return int(float(str(raw).strip()))


def _parse_float(raw: object) -> Optional[float]:
    if raw in (None, "", "NULL", "null", "NaN"):
        return None
    return float(str(raw).strip())


def read_feed_rows(source: Path) -> List[Dict[str, object]]:
    if not source.exists():
        return []
    if source.suffix.lower() == ".json":
        with source.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
            return list(data) if isinstance(data, list) else []
    with source.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def merge_daily_feeds(
    business_date: date,
    pos_rows: Iterable[Dict[str, object]],
    footfall_rows: Iterable[Dict[str, object]],
    labour_rows: Iterable[Dict[str, object]],
    stock_rows: Iterable[Dict[str, object]],
) -> List[StoreDailyInput]:
    merged: Dict[str, StoreDailyInput] = {}
    target_iso = business_date.isoformat()

    def _get_or_create(store_id: str) -> StoreDailyInput:
        if store_id not in merged:
            merged[store_id] = StoreDailyInput(
                store_id=store_id,
                business_date=business_date,
            )
        return merged[store_id]

    for row in pos_rows:
        if str(row.get("business_date", "")) != target_iso:
            continue
        rec = _get_or_create(str(row["store_id"]))
        rec.net_sales = _parse_float(row.get("net_sales"))
        rec.transactions = _parse_int(row.get("transactions"))

    for row in footfall_rows:
        if str(row.get("business_date", "")) != target_iso:
            continue
        rec = _get_or_create(str(row["store_id"]))
        rec.footfall = _parse_int(row.get("footfall"))

    for row in labour_rows:
        if str(row.get("business_date", "")) != target_iso:
            continue
        rec = _get_or_create(str(row["store_id"]))
        # Accept labour_cost directly or compute from labour_hours * hourly_rate
        cost = _parse_float(row.get("labour_cost"))
        if cost is None:
            hours = _parse_float(row.get("labour_hours"))
            rate = _parse_float(row.get("hourly_rate"))
            if hours is not None and rate is not None:
                cost = round(hours * rate, 4)
        rec.labour_cost = cost

    for row in stock_rows:
        if str(row.get("business_date", "")) != target_iso:
            continue
        rec = _get_or_create(str(row["store_id"]))
        rec.shrink_value = _parse_float(row.get("shrink_value"))
        rec.active_skus = _parse_int(row.get("active_skus"))
        rec.in_stock_skus = _parse_int(row.get("in_stock_skus"))

    for rec in merged.values():
        evaluate_record_completeness(rec)

    return sorted(merged.values(), key=lambda r: r.store_id)


def run_daily_pipeline(
    stores: Sequence[Store],
    pos_rows: Iterable[Dict[str, object]],
    footfall_rows: Iterable[Dict[str, object]],
    labour_rows: Iterable[Dict[str, object]],
    stock_rows: Iterable[Dict[str, object]],
    business_date: Optional[date] = None,
) -> PipelineRunReport:
    tz = ZoneInfo(settings.TIMEZONE)
    started_at = datetime.now(tz)
    target_date = business_date or get_previous_business_date(started_at)

    open_stores = [s for s in stores if s.is_open_on(target_date)]
    records = merge_daily_feeds(
        business_date=target_date,
        pos_rows=pos_rows,
        footfall_rows=footfall_rows,
        labour_rows=labour_rows,
        stock_rows=stock_rows,
    )
    summary = check_batch_completeness(open_stores, records)
    completed_at = datetime.now(tz)

    return PipelineRunReport(
        business_date=target_date,
        started_at=started_at,
        completed_at=completed_at,
        records=records,
        completeness_summary=summary,
    )


def run_from_directory(
    data_dir: Path,
    stores: Sequence[Store],
    business_date: Optional[date] = None,
) -> PipelineRunReport:
    pos_file = data_dir / "pos.csv" if (data_dir / "pos.csv").exists() else data_dir / "pos.json"
    ff_file = data_dir / "footfall.csv" if (data_dir / "footfall.csv").exists() else data_dir / "footfall.json"
    lab_file = data_dir / "labour.csv" if (data_dir / "labour.csv").exists() else data_dir / "labour.json"
    stk_file = data_dir / "stock.csv" if (data_dir / "stock.csv").exists() else data_dir / "stock.json"

    return run_daily_pipeline(
        stores=stores,
        pos_rows=read_feed_rows(pos_file),
        footfall_rows=read_feed_rows(ff_file),
        labour_rows=read_feed_rows(lab_file),
        stock_rows=read_feed_rows(stk_file),
        business_date=business_date,
    )