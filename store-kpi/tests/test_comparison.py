
from datetime import date

import pytest

from comparison.fair import fair_comparison
from models.store import StoreMaster
from models.kpi_value import ComputedValues


BUSINESS_DATE = date(2026, 12, 2)


def create_store(store_id, store_format="Medium"):
    return StoreMaster(
        store_id,
        store_format,
        2500,
        "Kerala",
        date(2023, 1, 1)
    )


def create_value(store_id, value, kpi_id="sales_per_sqft",
                 business_date=BUSINESS_DATE):
    return ComputedValues(
        store_id,
        business_date,
        kpi_id,
        1,
        value,
        "on_track",
        None
    )


# TEST 1: Successful fair comparison
def test_fair_comparison_success():

    stores = [
        create_store("S001"),
        create_store("S002"),
        create_store("S003")
    ]

    values = [
        create_value("S001", 20),
        create_value("S002", 25),
        create_value("S003", 30)
    ]

    result = fair_comparison(
        stores, values, "sales_per_sqft", BUSINESS_DATE
    )

    assert result["Medium"]["available"] is True
    assert result["Medium"]["median"] == 25

    assert result["Medium"]["results"] == {
        "S001": 80.0,
        "S002": 100.0,
        "S003": 120.0
    }


# TEST 2: Fewer than three stores
def test_fair_comparison_less_than_three_stores():

    stores = [
        create_store("S001"),
        create_store("S002")
    ]

    values = [
        create_value("S001", 20),
        create_value("S002", 25)
    ]

    result = fair_comparison(
        stores, values, "sales_per_sqft", BUSINESS_DATE
    )

    assert result["Medium"]["available"] is False
    assert result["Medium"]["median"] is None
    assert result["Medium"]["results"] == {}


# TEST 3: Ignore other KPIs and missing values
def test_fair_comparison_filters_kpi_values():

    stores = [
        create_store("S001"),
        create_store("S002"),
        create_store("S003")
    ]

    values = [
        create_value("S001", 20),
        create_value("S002", 25),
        create_value("S003", None),
        create_value("S001", 999, "conversion_rate")
    ]

    result = fair_comparison(
        stores, values, "sales_per_sqft", BUSINESS_DATE
    )

    # Only two valid matching KPI values remain
    assert result["Medium"]["available"] is False
    assert result["Medium"]["median"] is None


# TEST 4: Non-positive median raises ValueError
def test_fair_comparison_non_positive_median():

    stores = [
        create_store("S001"),
        create_store("S002"),
        create_store("S003")
    ]

    values = [
        create_value("S001", 0),
        create_value("S002", 0),
        create_value("S003", 0)
    ]

    with pytest.raises(
        ValueError,
        match="Format median must be positive"
    ):
        fair_comparison(
            stores, values, "sales_per_sqft", BUSINESS_DATE
        )
