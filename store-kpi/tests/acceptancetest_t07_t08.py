import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from catalogue.catalogue import create_standard_catalogue
from comparison.fair import build_format_index
from config import settings
from metrics.models import KPIValue
from pipeline.load import execute_pipeline, resolve_trading_date
from pipeline.models import Store
from web.store_manager_view import render_store_manager_payload

IST = ZoneInfo(settings.TIMEZONE)


def test_t07_fair_comparison():
    """T-07: Store value of 500 against format median of 400 ([300, 400, 500]) yields fair_index=125.0."""
    target_date = date(2026, 12, 18)
    ts = datetime(2026, 12, 19, 4, 0, tzinfo=IST)

    stores = [
        Store("S001", "Supermarket", 2500.0, "South", date(2020, 1, 1)),
        Store("S002", "Supermarket", 2400.0, "South", date(2020, 1, 1)),
        Store("S003", "Supermarket", 2600.0, "South", date(2020, 1, 1)),
    ]

    kpi_values = [
        KPIValue("S001", target_date, "SALES_PER_SQFT", 1, 500.0, "ON_TRACK", ts),
        KPIValue("S002", target_date, "SALES_PER_SQFT", 1, 400.0, "ON_TRACK", ts),
        KPIValue("S003", target_date, "SALES_PER_SQFT", 1, 300.0, "WATCH", ts),
    ]

    results = build_format_index(
        kpi_values=kpi_values,
        stores=stores,
        kpi_id="SALES_PER_SQFT",
        target_date=target_date,
        min_peers=3,
    )

    s001 = next(r for r in results if r.store_id == "S001")
    assert s001.format_median == 400.0
    assert s001.fair_index == 125.0
    assert s001.peer_count == 3


def test_t08_resolve_previous_trading_date():
    """T-08: Pipeline resolves the previous calendar day as the trading/business date."""
    run_clock = datetime(2026, 12, 19, 4, 0, tzinfo=IST)
    assert resolve_trading_date(run_clock) == date(2026, 12, 18)


def test_t08_pipeline_execution_and_audit():
    """T-08: execute_pipeline ingests daily feeds for eligible open stores."""
    store = Store("S001", "Supermarket", 2500.0, "South", date(2020, 1, 1))
    business_date = date(2026, 12, 18)

    outcome = execute_pipeline(
        stores=[store],
        pos_feed=[
            {
                "store_id": "S001",
                "business_date": business_date.isoformat(),
                "net_sales": 5000.0,
                "transactions": 50,
            }
        ],
        footfall_feed=[
            {
                "store_id": "S001",
                "business_date": business_date.isoformat(),
                "footfall": 200,
            }
        ],
        labour_feed=[
            {
                "store_id": "S001",
                "business_date": business_date.isoformat(),
                "labour_cost": 1200.0,
            }
        ],
        stock_feed=[
            {
                "store_id": "S001",
                "business_date": business_date.isoformat(),
                "active_skus": 100,
                "in_stock_skus": 80,
            }
        ],
        business_date=business_date,
    )

    assert outcome.business_date == business_date
    assert len(outcome.records) == 1
    assert outcome.records[0].store_id == "S001"


def test_t08_dashboard_displays_previous_day_kpi():
    """T-08: Store manager dashboard renders the previous day's KPI payload."""
    store = Store("S001", "Supermarket", 2500.0, "South", date(2020, 1, 1))
    business_date = date(2026, 12, 18)
    ts = datetime(2026, 12, 19, 4, 0, tzinfo=IST)
    catalogue = create_standard_catalogue()

    kpi_value = KPIValue(
        store_id="S001",
        business_date=business_date,
        kpi_id="CONVERSION_RATE",
        kpi_version=1,
        value=0.40,
        status="ON_TRACK",
        computed_at=ts,
    )

    payload = render_store_manager_payload(
        store=store,
        business_date=business_date,
        kpi_values=[kpi_value],
        catalogue=catalogue,
    )

    assert payload.store_id == "S001"
    assert payload.business_date == business_date
    assert isinstance(payload.daily_kpis, list)
    assert len(payload.daily_kpis) > 0