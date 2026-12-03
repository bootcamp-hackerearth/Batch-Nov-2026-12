
import pytest
from datetime import date

from pipeline.load import (
    filter_feed_data,
    load_stores,
    load_pos_data,
    load_footfall_data,
    load_labour_data,
    load_stock_data,
    check_feed_availability,
    build_daily_input,
    load_daily_inputs
)

from pipeline.exceptions import FeedUnavailableError


# ---------------- FIXTURES ----------------

@pytest.fixture
def feed_date():
    return date(2026, 12, 2)


@pytest.fixture
def complete_feeds():
    return {
        "pos": {
            "net_sales": 50000.0,
            "transactions": 400
        },
        "footfall": {
            "footfall": 1000
        },
        "labour": {
            "labour_cost": 50000.0
        },
        "stock": {
            "shrink_value": 500.0,
            "active_skus": 1000,
            "in_stock_skus": 950
        }
    }


# ---------------- FILTER FEED DATA ----------------

def test_filter_feed_data(feed_date):
    data = [
        {"store_id": "S001", "business_date": feed_date},
        {"store_id": "S002", "business_date": feed_date},
        {"store_id": "S003", "business_date": date(2026, 12, 1)}
    ]

    result = filter_feed_data(data, feed_date)

    assert len(result) == 2
    assert "S001" in result
    assert "S002" in result
    assert "S003" not in result


def test_filter_feed_data_empty(feed_date):
    result = filter_feed_data([], feed_date)

    assert result == {}


# ---------------- LOAD STORES ----------------

def test_load_stores():
    stores = load_stores()

    assert len(stores) == 3
    assert stores[0].store_id == "S001"


# ---------------- INDIVIDUAL FEED LOADERS ----------------

@pytest.mark.parametrize(
    "loader",
    [
        load_pos_data,
        load_footfall_data,
        load_labour_data,
        load_stock_data
    ]
)
def test_feed_loaders(loader, feed_date):
    result = loader(feed_date)

    assert len(result) == 3
    assert "S001" in result
    assert "S002" in result
    assert "S003" in result


# ---------------- FEED AVAILABILITY ----------------

def test_check_feed_availability():
    result = check_feed_availability({"S001": {}}, "POS")

    assert result is None


def test_check_feed_unavailable():
    with pytest.raises(FeedUnavailableError):
        check_feed_availability(None, "POS")


# ---------------- BUILD DAILY INPUT ----------------

def test_build_daily_input(complete_feeds, feed_date):
    result = build_daily_input(
        store_id="S001",
        business_date=feed_date,
        **complete_feeds
    )

    assert result.store_id == "S001"
    assert result.business_date == feed_date
    assert result.net_sales == 50000.0
    assert result.transactions == 400
    assert result.footfall == 1000
    assert result.labour_cost == 50000.0
    assert result.shrink_value == 500.0
    assert result.active_skus == 1000
    assert result.in_stock_skus == 950

    assert all(result.completeness_flags.values())


def test_build_daily_input_missing_data(complete_feeds, feed_date):
    complete_feeds["pos"]["net_sales"] = None

    result = build_daily_input(
        store_id="S001",
        business_date=feed_date,
        **complete_feeds
    )

    assert result.net_sales is None
    assert result.completeness_flags["net_sales"] is False
    assert result.completeness_flags["transactions"] is True


# ---------------- LOAD ALL DAILY INPUTS ----------------

def test_load_daily_inputs(feed_date):
    result = load_daily_inputs(feed_date)

    assert len(result) == 3

    # S001 has complete data
    assert result[0].store_id == "S001"
    assert all(result[0].completeness_flags.values())

    # S002 has missing POS data
    assert result[1].store_id == "S002"
    assert result[1].net_sales is None
    assert result[1].completeness_flags["net_sales"] is False

    # S003 has missing footfall data
    assert result[2].store_id == "S003"
    assert result[2].footfall is None
    assert result[2].completeness_flags["footfall"] is False
