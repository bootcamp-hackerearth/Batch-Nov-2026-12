import pytest
from datetime import date, datetime
from zoneinfo import ZoneInfo
from types import SimpleNamespace
from comparison.fair import calculate_format_index
from web.dashboard import build_store_dashboard
from pipeline.store import Store
from pipeline.load import DailyPipeline
from pipeline.kpi_store import KPIStore
from pipeline.daily_run import run_daily_for_store
from config import TIMEZONE

IST = ZoneInfo(TIMEZONE)

def test_t07_fair_comparison():
    store_value = 500
    format_values = [300, 400, 500]

    result = calculate_format_index(store_value, format_values)

    assert result == 125


def test_t08_dashboard_previous_day():
    store = SimpleNamespace(
        store_id="S001",
        format="Supermarket"
    )

    today = date(2026, 12, 19)

    result = build_store_dashboard(
        store,
        kpi_values=[],
        targets=[],
        today=today
    )

    assert result["business_date"] == date(2026, 12, 18)


def test_t08_pipeline_start_time():
    pipeline = DailyPipeline(
        pos_loader=lambda d: {"sales": 5000, "transactions": 50},
        footfall_loader=lambda d: {"count": 200},
        labour_loader=lambda d: {"cost": 1200},
        stock_loader=lambda d: {"in_stock_skus": 80}
    )

    store = Store(
        "S001", "Supermarket", 2500, "South",
        date(2020, 1, 1)
    )

    kpi_store = KPIStore()

    before_start = datetime(2026, 12, 19, 3, 59, tzinfo=IST)

    result = run_daily_for_store(
        pipeline, store, kpi_store, [], before_start
    )

    assert result["status"] == "scheduled"


def test_t08_pipeline_runs_at_0400():
    pipeline = DailyPipeline(
        pos_loader=lambda d: {"sales": 5000, "transactions": 50},
        footfall_loader=lambda d: {"count": 200},
        labour_loader=lambda d: {"cost": 1200},
        stock_loader=lambda d: {"in_stock_skus": 80}
    )

    store = Store(
        "S001", "Supermarket", 2500, "South",
        date(2020, 1, 1)
    )

    kpi_store = KPIStore()

    start_time = datetime(2026, 12, 19, 4, 0, tzinfo=IST)

    result = run_daily_for_store(
        pipeline, store, kpi_store, [], start_time
    )

    assert result["status"] == "complete"
    assert result["dashboard"]["business_date"] == date(2026, 12, 18)
    assert result["dashboard_timing"] == "on_time"


def test_t08_dashboard_deadline():
    pipeline = DailyPipeline(
        pos_loader=lambda d: {"sales": 5000, "transactions": 50},
        footfall_loader=lambda d: {"count": 200},
        labour_loader=lambda d: {"cost": 1200},
        stock_loader=lambda d: {"in_stock_skus": 80}
    )

    store = Store(
        "S001", "Supermarket", 2500, "South",
        date(2020, 1, 1)
    )

    kpi_store = KPIStore()

    deadline = datetime(2026, 12, 19, 7, 0, tzinfo=IST)

    result = run_daily_for_store(
        pipeline, store, kpi_store, [], deadline
    )

    assert result["dashboard_timing"] == "on_time"
    assert result["dashboard"]["business_date"] == date(2026, 12, 18)


def test_t08_dashboard_late():
    pipeline = DailyPipeline(
        pos_loader=lambda d: {"sales": 5000, "transactions": 50},
        footfall_loader=lambda d: {"count": 200},
        labour_loader=lambda d: {"cost": 1200},
        stock_loader=lambda d: {"in_stock_skus": 80}
    )

    store = Store(
        "S001", "Supermarket", 2500, "South",
        date(2020, 1, 1)
    )

    kpi_store = KPIStore()

    late_time = datetime(2026, 12, 19, 7, 1, tzinfo=IST)

    result = run_daily_for_store(
        pipeline, store, kpi_store, [], late_time
    )

    assert result["dashboard_timing"] == "late"
    assert result["dashboard"]["business_date"] == date(2026, 12, 18)


def test_t08_dashboard_displays_previous_day_kpi():
    store = SimpleNamespace(
        store_id="S001",
        format="Supermarket"
    )

    kpi_value = SimpleNamespace(
        store_id="S001",
        business_date=date(2026, 12, 18),
        kpi_id="CONV",
        value=0.40
    )

    result = build_store_dashboard(
        store,
        kpi_values=[kpi_value],
        targets=[],
        today=date(2026, 12, 19)
    )

    conversion = next(
        kpi for kpi in result["kpis"]
        if kpi["kpi_id"] == "CONV"
    )

    assert result["business_date"] == date(2026, 12, 18)
    assert conversion["value"] == 0.40