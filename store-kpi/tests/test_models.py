
from datetime import date, datetime

from models.store import StoreMaster
from models.store_input import StoreDailyInput
from models.kpi_value import ComputedValues


def test_store_creation():
    store = StoreMaster(
        "S001",
        "Medium",
        2500,
        "Kerala",
        date(2023, 1, 1)
    )

    assert store.store_id == "S001"
    assert store.format == "Medium"
    assert store.selling_area_sqft == 2500


def test_store_str():
    store = StoreMaster(
        "S001",
        "Medium",
        2500,
        "Kerala",
        date(2023, 1, 1)
    )

    assert str(store) == "Store S001 of format Medium"


def test_store_repr():
    store = StoreMaster(
        "S001",
        "Medium",
        2500,
        "Kerala",
        date(2023, 1, 1)
    )

    assert "StoreMaster" in repr(store)
    assert "S001" in repr(store)


def test_store_equality():
    store1 = StoreMaster(
        "S001", "Medium", 2500,
        "Kerala", date(2023, 1, 1)
    )

    store2 = StoreMaster(
        "S001", "Large", 5000,
        "Tamil Nadu", date(2024, 1, 1)
    )

    assert store1 == store2


def test_store_inequality():
    store1 = StoreMaster(
        "S001", "Medium", 2500,
        "Kerala", date(2023, 1, 1)
    )

    store2 = StoreMaster(
        "S002", "Large", 5000,
        "Kerala", date(2023, 1, 1)
    )

    assert store1 != store2


def test_store_comparison():
    small = StoreMaster(
        "S001", "Small", 1500,
        "Kerala", date(2023, 1, 1)
    )

    large = StoreMaster(
        "S002", "Large", 3000,
        "Kerala", date(2023, 1, 1)
    )

    assert small < large
    assert large > small


def test_store_daily_input_creation():
    raw = StoreDailyInput(
        "S001",
        date(2026, 12, 2),
        50000,
        200,
        600,
        5000,
        500,
        1000,
        950
    )

    assert raw.store_id == "S001"
    assert raw.net_sales == 50000
    assert raw.transactions == 200


def test_store_daily_input_completeness():
    raw = StoreDailyInput(
        "S001",
        date(2026, 12, 2),
        50000,
        None,
        600,
        5000,
        500,
        1000,
        950
    )

    assert raw.completeness_flag["net_sales"] is True
    assert raw.completeness_flag["transactions"] is False


def test_computed_values_creation():
    result = ComputedValues(
        "S001",
        date(2026, 12, 2),
        "conversion_rate",
        1,
        40.0,
        "on_track",
        datetime.now()
    )

    assert result.store_id == "S001"
    assert result.value == 40.0
    assert result.status == "on_track"
