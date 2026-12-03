from datetime import date, datetime
from zoneinfo import ZoneInfo

from config import TIMEZONE


def is_completed_business_day(business_date: date, current_time: datetime | None = None) -> bool:
    tz = ZoneInfo(TIMEZONE)
    now = current_time.astimezone(tz) if current_time else datetime.now(tz)
    return business_date < now.date()


def load_daily_inputs(rows: list[dict], target_date: date, current_time: datetime | None = None) -> list[dict]:
    if not is_completed_business_day(target_date, current_time):
        raise ValueError(f"{target_date} is not a completed business day yet")

    result = []
    for row in rows:
        if row.get("business_date") == target_date:
            record = dict(row)
            flags = dict(record.get("completeness_flags") or {})
            flags.setdefault("pos", record.get("net_sales") is not None and record.get("transactions") is not None)
            flags.setdefault("footfall", record.get("footfall") is not None)
            flags.setdefault("labour", record.get("labour_cost") is not None)
            flags.setdefault("stock", record.get("in_stock_skus") is not None and record.get("active_skus") is not None)
            record["completeness_flags"] = flags
            result.append(record)
    return result