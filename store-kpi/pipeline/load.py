
from datetime import date
import logging

from pipeline.exceptions import FeedUnavailableError
from pipeline.decorators import timed
from pipeline.validate import validate_business_date, is_feed_complete

logger = logging.getLogger(__name__)

# 1. MOCK SOURCE DATA

MOCK_DATE = date(2026, 12, 3)

POS_DATA = [
    {"store_id": "S001", "business_date": MOCK_DATE, "net_sales": 50000.0, "transactions": 400},
    {"store_id": "S002", "business_date": MOCK_DATE, "net_sales": None, "transactions": None},
    {"store_id": "S003", "business_date": MOCK_DATE, "net_sales": 22000.0, "transactions": 260},
    {"store_id": "S004", "business_date": MOCK_DATE, "net_sales": 60500.0, "transactions": 500},
    {"store_id": "S005", "business_date": MOCK_DATE, "net_sales": 52000.0, "transactions": 280},
    {"store_id": "S006", "business_date": MOCK_DATE, "net_sales": 140000.0, "transactions": 550},
]

FOOTFALL_DATA = [
    {"store_id": "S001", "business_date": MOCK_DATE, "footfall": 1000},
    {"store_id": "S002", "business_date": MOCK_DATE, "footfall": 1100},
    {"store_id": "S003", "business_date": MOCK_DATE, "footfall": None},
    {"store_id": "S004", "business_date": MOCK_DATE, "footfall": 1250},
    {"store_id": "S005", "business_date": MOCK_DATE, "footfall": 750},
    {"store_id": "S006", "business_date": MOCK_DATE, "footfall": 1400},
]

LABOUR_DATA = [
    {"store_id": "S001", "business_date": MOCK_DATE, "labour_cost": 5000.0},
    {"store_id": "S002", "business_date": MOCK_DATE, "labour_cost": 6000.0},
    {"store_id": "S003", "business_date": MOCK_DATE, "labour_cost": 2200.0},
    {"store_id": "S004", "business_date": MOCK_DATE, "labour_cost": 4800.0},
    {"store_id": "S005", "business_date": MOCK_DATE, "labour_cost": 8000.0},
    {"store_id": "S006", "business_date": MOCK_DATE, "labour_cost": 17000.0},
]

STOCK_DATA = [
    {"store_id": "S001", "business_date": MOCK_DATE, "shrink_value": 500.0, "active_skus": 1000, "in_stock_skus": 950},
    {"store_id": "S002", "business_date": MOCK_DATE, "shrink_value": 620.0, "active_skus": 1200, "in_stock_skus": 1110},
    {"store_id": "S003", "business_date": MOCK_DATE, "shrink_value": 160.0, "active_skus": 400, "in_stock_skus": 385},
    {"store_id": "S004", "business_date": MOCK_DATE, "shrink_value": 550.0, "active_skus": 1100, "in_stock_skus": 1078},
    {"store_id": "S005", "business_date": MOCK_DATE, "shrink_value": 600.0, "active_skus": 550, "in_stock_skus": 520},
    {"store_id": "S006", "business_date": MOCK_DATE, "shrink_value": 1500.0, "active_skus": 1100, "in_stock_skus": 1060},
]


# 2. COMMON FEED FILTER

def filter_feed_data(data: list, business_date: date) -> dict:
    """Filter feed records by date and index by store_id."""

    validate_business_date(business_date)

    return {
        record["store_id"]: record
        for record in data
        if record["business_date"] == business_date
    }


# 3. INDIVIDUAL FEED LOADERS

@timed
def load_pos_data(business_date: date) -> dict:
    return filter_feed_data(POS_DATA, business_date)


@timed
def load_footfall_data(business_date: date) -> dict:
    return filter_feed_data(FOOTFALL_DATA, business_date)


@timed
def load_labour_data(business_date: date) -> dict:
    return filter_feed_data(LABOUR_DATA, business_date)


@timed
def load_stock_data(business_date: date) -> dict:
    return filter_feed_data(STOCK_DATA, business_date)


# 4. FEED AVAILABILITY CHECK

def check_feed_availability(data: dict | None, feed_name: str) -> None:
    """Check whether the entire feed was retrieved."""

    if data is None:
        raise FeedUnavailableError(f"{feed_name} feed is unavailable.")


# 5. BUILD DAILY INPUT

def build_daily_input(
    store_id: str,
    business_date: date,
    pos: dict | None,
    footfall: dict | None,
    labour: dict | None,
    stock: dict | None,
) -> dict:
    """Combine four feeds into one daily input record."""

    completeness_flags = {
    "net_sales": is_feed_complete(pos, ["net_sales"]),
    "transactions": is_feed_complete(pos, ["transactions"]),
    "footfall": is_feed_complete(footfall, ["footfall"]),
    "labour": is_feed_complete(labour, ["labour_cost"]),
    "stock": is_feed_complete(
        stock,
        ["shrink_value", "active_skus", "in_stock_skus"]
        ),
    }

    return {
        "store_id": store_id,
        "business_date": business_date,
        "net_sales": pos.get("net_sales") if pos else None,
        "transactions": pos.get("transactions") if pos else None,
        "footfall": footfall.get("footfall") if footfall else None,
        "labour_cost": labour.get("labour_cost") if labour else None,
        "shrink_value": stock.get("shrink_value") if stock else None,
        "active_skus": stock.get("active_skus") if stock else None,
        "in_stock_skus": stock.get("in_stock_skus") if stock else None,
        "completeness_flags": completeness_flags,
    }


# 6. LOAD ALL DAILY INPUTS

@timed
def load_daily_inputs(business_date: date, store_ids: list) -> list:
    """Load and combine all feeds for every store."""

    validate_business_date(business_date)

    pos_data = load_pos_data(business_date)
    footfall_data = load_footfall_data(business_date)
    labour_data = load_labour_data(business_date)
    stock_data = load_stock_data(business_date)

    check_feed_availability(pos_data, "POS")
    check_feed_availability(footfall_data, "Footfall")
    check_feed_availability(labour_data, "Labour")
    check_feed_availability(stock_data, "Stock")

    daily_inputs = []

    for store_id in store_ids:
        daily_input = build_daily_input(
            store_id,
            business_date,
            pos_data.get(store_id),
            footfall_data.get(store_id),
            labour_data.get(store_id),
            stock_data.get(store_id),
        )

        daily_inputs.append(daily_input)

    logger.info(
        "Loaded %d daily input records for %s",
        len(daily_inputs),
        business_date
    )

    return daily_inputs
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    test_date = date(2026, 12, 3)
    store_ids = ["S001", "S002", "S003", "S004", "S005", "S006"]

    results = load_daily_inputs(test_date, store_ids)

    for item in results:
        print("\nStore:", item["store_id"])
        print("Business Date:", item["business_date"])
        print("Net Sales:", item["net_sales"])
        print("Completeness:", item["completeness_flags"])