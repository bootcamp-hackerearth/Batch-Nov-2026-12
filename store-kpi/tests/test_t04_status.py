from datetime import date, datetime
from catalogue import KPICatalogue
from metrics import (
    Target,
    TargetBook,
    apply_targets,
    attainment_ratio,
    run_kpi_computation,
    score_status,
)
from pipeline import Store, StoreDailyInput

#2
def test_r02_status_thresholds_boundary_values() -> None:
    # Higher is better: >=98 ON_TRACK, 90..97.99 WATCH, <90 OFF_TRACK
    assert score_status(98.0, 100.0, higher_is_better=True) == "ON_TRACK"
    assert score_status(97.99, 100.0, higher_is_better=True) == "WATCH"
    assert score_status(90.0, 100.0, higher_is_better=True) == "WATCH"
    assert score_status(89.99, 100.0, higher_is_better=True) == "OFF_TRACK"
    assert score_status(None, 100.0, higher_is_better=True) == "INCOMPLETE"
    assert score_status(95.0, None, higher_is_better=True) == "NO_TARGET"

    # Lower is better (e.g., Labour Cost % target 15.0%)
    assert attainment_ratio(15.0, 15.0, higher_is_better=False) == 100.0
    assert score_status(15.0, 15.0, higher_is_better=False) == "ON_TRACK"
    assert score_status(16.0, 15.0, higher_is_better=False) == "WATCH"      # 93.75% attainment
    assert score_status(18.0, 15.0, higher_is_better=False) == "OFF_TRACK"  # 83.33% attainment


def test_apply_targets_across_store_formats(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    target_book: TargetBook,
    completed_day: date,
    fixed_clock: datetime,
) -> None:
    inputs = [
        StoreDailyInput("S01", completed_day, net_sales=99000.0, transactions=180, footfall=600, labour_cost=14000.0),
        StoreDailyInput("S04", completed_day, net_sales=500000.0, transactions=500, footfall=1500, labour_cost=70000.0),
    ]
    raw_vals = run_kpi_computation(
        completed_day, [sample_stores[0], sample_stores[3]], inputs, catalogue, reference_clock=fixed_clock
    )
    scored = apply_targets(raw_vals, [sample_stores[0], sample_stores[3]], target_book, catalogue)
    by_store_kpi = {(kv.store_id, kv.kpi_id): kv for kv in scored}

    # S01 Express: 99k / 100k = 99% -> ON_TRACK
    assert by_store_kpi[("S01", "NET_SALES")].status == "ON_TRACK"
    # S04 Flagship: 500k / 600k = 83.33% -> OFF_TRACK
    assert by_store_kpi[("S04", "NET_SALES")].status == "OFF_TRACK"
    # S04 Flagship CONVERSION_RATE has no target defined -> NO_TARGET
    assert by_store_kpi[("S04", "CONVERSION_RATE")].status == "NO_TARGET"