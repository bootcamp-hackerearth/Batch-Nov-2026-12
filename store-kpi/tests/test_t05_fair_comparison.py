from datetime import date, datetime
import pytest
from catalogue import KPICatalogue
from comparison import build_fair_comparison_response, build_format_index
from metrics import run_kpi_computation
from pipeline import Store, StoreDailyInput

#2
def test_f05_format_median_index_and_ranking(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    completed_day: date,
    fixed_clock: datetime,
) -> None:
    # 3 Express stores with Sales/SqFt = 40, 50, 65 -> median = 50
    express_stores = sample_stores[:3]
    inputs = [
        StoreDailyInput("S01", completed_day, net_sales=72000.0),   # 72000 / 1800 = 40 -> index 80.0
        StoreDailyInput("S02", completed_day, net_sales=100000.0),  # 100000 / 2000 = 50 -> index 100.0
        StoreDailyInput("S03", completed_day, net_sales=143000.0),  # 143000 / 2200 = 65 -> index 130.0
    ]
    vals = run_kpi_computation(
        completed_day, express_stores, inputs, catalogue, reference_clock=fixed_clock
    )
    ranked = build_format_index(vals, express_stores, target_date=completed_day)

    assert [r.store_id for r in ranked] == ["S03", "S02", "S01"]
    assert ranked[0].fair_index == 130.0
    assert ranked[1].fair_index == 100.0
    assert ranked[2].fair_index == 80.0
    assert ranked[1].format_median == 50.0


def test_r06_requires_at_least_three_stores_in_format(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    completed_day: date,
    fixed_clock: datetime,
) -> None:
    # Only 2 Flagship stores exist in sample_stores -> R-06 blocks comparison
    flagship_stores = sample_stores[3:]
    inputs = [
        StoreDailyInput("S04", completed_day, net_sales=600000.0),
        StoreDailyInput("S05", completed_day, net_sales=700000.0),
    ]
    vals = run_kpi_computation(
        completed_day, flagship_stores, inputs, catalogue, reference_clock=fixed_clock
    )

    resp = build_fair_comparison_response(vals, flagship_stores, "Flagship", completed_day)
    assert resp["eligible"] is False
    assert "R-06" in resp["reason"]

    with pytest.raises(ValueError, match="R-06"):
        build_format_index(vals, flagship_stores, min_peers=2)