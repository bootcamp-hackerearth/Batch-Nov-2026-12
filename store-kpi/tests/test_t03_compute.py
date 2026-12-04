from datetime import date, datetime, timezone
import pytest
from catalogue import KPICatalogue
from metrics import evaluate_kpi, run_kpi_computation
from metrics.compute import assert_completed_business_day
from pipeline import Store, StoreDailyInput

#3
def test_r01_rejects_incomplete_or_future_business_day(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    fixed_clock: datetime,
) -> None:
    # fixed_clock is 2026-12-02 04:00 UTC (09:30 IST), so 2026-12-02 is still trading
    with pytest.raises(ValueError, match="R-01"):
        assert_completed_business_day(date(2026, 12, 2), reference_clock=fixed_clock)

    with pytest.raises(ValueError, match="R-01"):
        run_kpi_computation(
            business_date=date(2026, 12, 2),
            stores=sample_stores,
            daily_inputs=[],
            catalogue=catalogue,
            reference_clock=fixed_clock,
        )


def test_worked_kpi_calculations_and_r04_selling_area(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    completed_day: date,
    fixed_clock: datetime,
) -> None:
    s01 = sample_stores[0]  # 1800 sqft
    daily = StoreDailyInput(
        store_id="S01",
        business_date=completed_day,
        net_sales=90000.0,
        transactions=180,
        footfall=600,
        labour_cost=13500.0,
        shrink_value=900.0,
        active_skus=500,
        in_stock_skus=480,
    )

    results = {
        kv.kpi_id: kv
        for kv in run_kpi_computation(
            completed_day, [s01], [daily], catalogue, reference_clock=fixed_clock
        )
    }

    assert results["NET_SALES"].value == 90000.0
    assert results["ATV"].value == 500.0
    assert results["CONVERSION_RATE"].value == 30.0
    assert results["LABOUR_COST_PCT"].value == 15.0
    assert results["SHRINKAGE_PCT"].value == 1.0
    assert results["AVAILABILITY_PCT"].value == 96.0
    assert results["SALES_PER_SQFT"].value == 50.0  # 90000 / 1800 (R-04)

    # Store not yet open on business_date must be rejected by R-04
    future_store = Store("S99", "Express", 1500.0, "South", date(2026, 12, 15))
    sales_sqft_def = catalogue.resolve_for_date("SALES_PER_SQFT", completed_day)
    assert sales_sqft_def is not None
    with pytest.raises(ValueError, match="R-04"):
        evaluate_kpi(
            sales_sqft_def, future_store, completed_day, daily, reference_clock=fixed_clock
        )


def test_missing_feeds_and_zero_denominators_produce_incomplete(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    completed_day: date,
    fixed_clock: datetime,
) -> None:
    s01 = sample_stores[0]
    partial = StoreDailyInput(
        store_id="S01",
        business_date=completed_day,
        net_sales=50000.0,
        transactions=100,
        footfall=0,       # Zero denominator
        labour_cost=None, # Missing feed
    )

    results = {
        kv.kpi_id: kv
        for kv in run_kpi_computation(
            completed_day, [s01], [partial], catalogue, reference_clock=fixed_clock
        )
    }
    assert results["NET_SALES"].value == 50000.0
    assert results["CONVERSION_RATE"].value is None
    assert results["CONVERSION_RATE"].status == "INCOMPLETE"
    assert results["LABOUR_COST_PCT"].value is None
    assert results["LABOUR_COST_PCT"].status == "INCOMPLETE"