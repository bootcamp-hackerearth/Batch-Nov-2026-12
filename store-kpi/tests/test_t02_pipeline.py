import json
from datetime import date, datetime, timezone
from pathlib import Path
import pytest
from pipeline import (
    Store,
    StoreDailyInput,
    assemble_store_inputs,
    audit_daily_batch,
    execute_pipeline,
    load_source_rows,
    resolve_trading_date,
    tag_completeness,
)
from pipeline.completeness import blocked_kpis_for_record

#4
def test_store_and_daily_input_models() -> None:
    s = Store("S01", "Express", 1800.0, "South", date(2026, 3, 1))
    assert s.is_open_on(date(2026, 2, 28)) is False
    assert s.is_open_on(date(2026, 3, 1)) is True
    assert Store.from_dict(s.to_dict()) == s

    with pytest.raises(ValueError):
        Store("S99", "Express", 0.0, "South", date(2026, 1, 1))

    with pytest.raises(ValueError):
        StoreDailyInput("S01", date(2026, 12, 1), active_skus=100, in_stock_skus=105)


def test_resolve_trading_date_ist() -> None:
    # 04:00 IST on 2026-12-02 corresponds to 2026-12-01 22:30 UTC
    utc_dt = datetime(2026, 12, 1, 22, 30, tzinfo=timezone.utc)
    assert resolve_trading_date(utc_dt) == date(2026, 12, 1)


def test_load_source_rows_csv_and_json(tmp_path: Path) -> None:
    csv_file = tmp_path / "pos.csv"
    csv_file.write_text("store_id,business_date,net_sales\nS01,2026-12-01,50000\n", encoding="utf-8")
    assert load_source_rows(csv_file) == [
        {"store_id": "S01", "business_date": "2026-12-01", "net_sales": "50000"}
    ]

    json_file = tmp_path / "footfall.json"
    json_file.write_text(json.dumps([{"store_id": "S01", "footfall": 300}]), encoding="utf-8")
    assert load_source_rows(json_file) == [{"store_id": "S01", "footfall": 300}]
    assert load_source_rows(tmp_path / "missing.csv") == []


def test_pipeline_assembly_and_completeness_r03(sample_stores: list[Store], completed_day: date) -> None:
    outcome = execute_pipeline(
        stores=sample_stores,
        pos_feed=[
            {"store_id": "S01", "business_date": "2026-12-01", "net_sales": 90000, "transactions": 180},
            {"store_id": "S02", "business_date": "2026-12-01", "net_sales": 100000, "transactions": 200},
        ],
        footfall_feed=[
            {"store_id": "S01", "business_date": "2026-12-01", "footfall": 600},
            # S02 missing footfall
        ],
        labour_feed=[
            {"store_id": "S01", "business_date": "2026-12-01", "labour_hours": 50, "hourly_rate": 250},
            {"store_id": "S02", "business_date": "2026-12-01", "labour_cost": 14000},
        ],
        stock_feed=[
            {"store_id": "S01", "business_date": "2026-12-01", "shrink_value": 900, "active_skus": 500, "in_stock_skus": 485},
            {"store_id": "S02", "business_date": "2026-12-01", "shrink_value": 1000, "active_skus": 500, "in_stock_skus": 490},
        ],
        business_date=completed_day,
    )

    assert outcome.business_date == completed_day
    assert outcome.audit.complete_stores == ["S01"]
    assert outcome.audit.incomplete_stores == ["S02"]
    assert outcome.audit.missing_stores == ["S03", "S04", "S05"]
    assert outcome.audit.passed is False

    s01 = next(r for r in outcome.records if r.store_id == "S01")
    assert s01.labour_cost == 12500.0
    assert s01.completeness_flags == {"pos": "OK", "footfall": "OK", "labour": "OK", "stock": "OK"}

    s02 = next(r for r in outcome.records if r.store_id == "S02")
    assert s02.completeness_flags["footfall"] == "MISSING"
    assert "CONVERSION_RATE" in blocked_kpis_for_record(s02)
    assert "NET_SALES" not in blocked_kpis_for_record(s02)