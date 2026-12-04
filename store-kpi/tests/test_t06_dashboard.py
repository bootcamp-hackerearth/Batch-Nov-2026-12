from datetime import date, datetime, timedelta
from catalogue import KPICatalogue
from metrics import TargetBook, apply_targets, run_kpi_computation
from pipeline import Store, StoreDailyInput
from web import render_store_manager_payload

#1
def test_f06_store_manager_dashboard_trend_and_worst_three(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    target_book: TargetBook,
    completed_day: date,
    fixed_clock: datetime,
) -> None:
    s01 = sample_stores[0]
    all_scored = []

    # Populate 6 prior days plus completed_day (leaving day - 3 missing to test gap handling)
    for offset in range(6, -1, -1):
        day = completed_day - timedelta(days=offset)
        if offset == 3:
            continue
        daily = StoreDailyInput(
            store_id="S01",
            business_date=day,
            net_sales=70000.0,         # 70% of 100k target -> OFF_TRACK (worst #1)
            transactions=140,
            footfall=560,              # 25% vs 30% target -> 83.33% -> OFF_TRACK (worst #2)
            labour_cost=11200.0,       # 16% vs 15% target -> 93.75% -> WATCH (worst #3)
            shrink_value=700.0,        # 1.0% vs 1.5% target -> 150% -> ON_TRACK
            active_skus=500,
            in_stock_skus=490,         # 98% vs 96% target -> 102.08% -> ON_TRACK
        )
        raw = run_kpi_computation(day, [s01], [daily], catalogue, reference_clock=fixed_clock)
        all_scored.extend(apply_targets(raw, [s01], target_book, catalogue))

    dashboard = render_store_manager_payload(
        store=s01,
        business_date=completed_day,
        kpi_values=all_scored,
        catalogue=catalogue,
        target_book=target_book,
    )

    assert len(dashboard.daily_kpis) == 7
    assert len(dashboard.seven_day_trend["NET_SALES"]) == 7
    missing_gap_day = (completed_day - timedelta(days=3)).isoformat()
    gap_point = next(p for p in dashboard.seven_day_trend["NET_SALES"] if p["business_date"] == missing_gap_day)
    assert gap_point["value"] is None
    assert gap_point["status"] == "INCOMPLETE"

    assert [k.kpi_id for k in dashboard.bottom_three_kpis] == [
        "NET_SALES",
        "SALES_PER_SQFT",
        "CONVERSION_RATE",
    ]
    assert dashboard.incomplete_alert is False
    assert dashboard.serialize()["store_id"] == "S01"