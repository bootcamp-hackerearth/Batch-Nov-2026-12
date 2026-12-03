
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from pipeline.exceptions import FutureDateError
from config import TIMEZONE


def get_previous_business_date() -> date:
    """Return the previous calendar date in IST."""

    today = datetime.now(ZoneInfo(TIMEZONE)).date()

    return today - timedelta(days=1)


def validate_business_date(business_date: date) -> None:
    """Prevent processing future business dates. (R-01)"""

    today = datetime.now(ZoneInfo(TIMEZONE)).date()

    if business_date >= today:
        raise FutureDateError(f"Business date {business_date} is in the future.")


def is_feed_complete(data: dict | None, required_fields: list) -> bool:
    """Check whether all required fields are available."""

    if data is None:
        return False

    return all(data.get(field) is not None for field in required_fields)
