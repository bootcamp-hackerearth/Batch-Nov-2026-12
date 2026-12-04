import sys
from datetime import date, datetime, timezone
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from catalogue import KPICatalogue, create_standard_catalogue
from metrics import Target, TargetBook
from pipeline import Store

#Arrange   Act    Assert
@pytest.fixture
def fixed_clock() -> datetime:
    return datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)


@pytest.fixture
def completed_day() -> date:
    return date(2026, 12, 1)


@pytest.fixture
def sample_stores() -> list[Store]:
    return [
        Store("S01", "Express", 1800.0, "South", date(2024, 1, 1)),
        Store("S02", "Express", 2000.0, "South", date(2024, 1, 1)),
        Store("S03", "Express", 2200.0, "North", date(2024, 1, 1)),
        Store("S04", "Flagship", 12000.0, "West", date(2024, 1, 1)),
        Store("S05", "Flagship", 14000.0, "West", date(2024, 6, 1)),
    ]


@pytest.fixture
def catalogue() -> KPICatalogue:
    return create_standard_catalogue(start_date=date(2026, 1, 1))


@pytest.fixture
def target_book() -> TargetBook:
    return TargetBook(
        [
            Target("Express", "2026-12", "NET_SALES", 100000.0),
            Target("Express", "2026-12", "CONVERSION_RATE", 30.0),
            Target("Express", "2026-12", "LABOUR_COST_PCT", 15.0),
            Target("Express", "2026-12", "ATV", 500.0),
            Target("Express", "2026-12", "SHRINKAGE_PCT", 1.5),
            Target("Express", "2026-12", "AVAILABILITY_PCT", 96.0),
            Target("Express", "2026-12", "SALES_PER_SQFT", 50.0),
            Target("Flagship", "2026-12", "NET_SALES", 600000.0),
        ]
    )