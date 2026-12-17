from datetime import date, datetime
from zoneinfo import ZoneInfo
import pytest

from catalogue.definitions import KpiCatalogue, KpiDefinition
from comparison.fair import InsufficientFormatPeersError, compute_fair_comparison_index
from metrics.compute import compute_store_kpi
from metrics.status import evaluate_status
from pipeline.load import is_completed_business_day, load_daily_inputs


def make_test_catalogue() -> KpiCatalogue:
    cat = KpiCatalogue()
    cat.add_version(
        KpiDefinition(
            kpi_id="sales_per_sqft",
            version=1,
            name="Sales per Square Foot",
            formula_text="net_sales / selling_area_sqft",
            unit="currency_per_sqft",
            higher_is_better=True,
            owner="Store Operations",
            effective_from=date(2025, 1, 1),
            calculator=lambda x: float(x["net_sales"]) / float(x["selling_area_sqft"]),
        )
    )
    cat.add_version(
        KpiDefinition(
            kpi_id="conversion_rate",
            version=1,
            name="Conversion Rate",
            formula_text="transactions / footfall",
            unit="ratio",
            higher_is_better=True,
            owner="Store Operations",
            effective_from=date(2025, 1, 1),
            calculator=lambda x: float(x["transactions"]) / float(x["footfall"]),
        )
    )
    cat.add_version(
        KpiDefinition(
            kpi_id="avg_transaction_value",
            version=1,
            name="Average Transaction Value",
            formula_text="net_sales / transactions",
            unit="currency",
            higher_is_better=True,
            owner="Merchandising",
            effective_from=date(2025, 1, 1),
            calculator=lambda x: float(x["net_sales"]) / float(x["transactions"]),
        )
    )
    cat.add_version(
        KpiDefinition(
            kpi_id="labour_pct",
            version=1,
            name="Labour Percentage",
            formula_text="100 * labour_cost / net_sales",
            unit="percent",
            higher_is_better=False,
            owner="Workforce Management",
            effective_from=date(2025, 1, 1),
            calculator=lambda x: 100.0 * float(x["labour_cost"]) / float(x["net_sales"]),
        )
    )
    return cat


def test_t01_conversion_rate():
    cat = make_test_catalogue()
    result = compute_store_kpi(
        store_id="S01",
        business_date=date(2026, 3, 15),
        kpi_id="conversion_rate",
        daily_input={"transactions": 400, "footfall": 1000},
        selling_area_sqft=2000,
        catalogue=cat,
    )
    assert result.status != "missing"
    assert result.value == pytest.approx(0.40)


def test_t02_labour_pct():
    cat = make_test_catalogue()
    result = compute_store_kpi(
        store_id="S01",
        business_date=date(2026, 3, 15),
        kpi_id="labour_pct",
        daily_input={"labour_cost": 50000, "net_sales": 400000},
        selling_area_sqft=2000,
        catalogue=cat,
    )
    assert result.value == pytest.approx(12.5)


def test_t03_status_higher_is_better_watch():
    assert evaluate_status(actual=97, target=100, higher_is_better=True) == "watch"


def test_t04_status_lower_is_better_watch():
    assert evaluate_status(actual=13.2, target=12, higher_is_better=False) == "watch"


def test_t05_missing_pos_data():
    cat = make_test_catalogue()
    bad_input = {"net_sales": None, "transactions": None}
    for kpi_id in ["sales_per_sqft", "avg_transaction_value"]:
        result = compute_store_kpi(
            store_id="S05",
            business_date=date(2026, 3, 10),
            kpi_id=kpi_id,
            daily_input=bad_input,
            selling_area_sqft=2500,
            catalogue=cat,
        )
        assert result.status == "missing"
        assert result.value is None


def test_t06_restatement():
    cat = make_test_catalogue()
    cat.add_version(
        KpiDefinition(
            kpi_id="conversion_rate",
            version=2,
            name="Conversion Rate v2",
            formula_text="transactions / footfall",
            unit="ratio",
            higher_is_better=True,
            owner="Store Operations",
            effective_from=date(2026, 3, 1),
            calculator=lambda x: float(x["transactions"]) / float(x["footfall"]),
        )
    )

    assert cat.get_effective_definition("conversion_rate", date(2026, 2, 28)).version == 1
    assert cat.get_effective_definition("conversion_rate", date(2026, 3, 10)).version == 2

    rows = [
        {
            "store_id": "S01",
            "business_date": date(2026, 3, 5),
            "kpi_id": "conversion_rate",
            "kpi_version": 1,
            "value": 0.30,
            "status": "on_track",
            "inputs": {"transactions": 300, "footfall": 1000},
        }
    ]

    with pytest.raises(PermissionError):
        cat.restate_range("conversion_rate", 2, rows, date(2026, 3, 1), date(2026, 3, 31), is_admin=False)

    updated = cat.restate_range("conversion_rate", 2, rows, date(2026, 3, 1), date(2026, 3, 31), is_admin=True)
    assert rows[0]["kpi_version"] == 1
    assert updated[0]["kpi_version"] == 2


def test_t07_fair_comparison():
    index = compute_fair_comparison_index(store_value=500, format_peer_values=[300, 400, 500])
    assert index == pytest.approx(125.0)

    with pytest.raises(InsufficientFormatPeersError):
        compute_fair_comparison_index(store_value=500, format_peer_values=[400, 500])


def test_t08_completed_business_day():
    ist = ZoneInfo("Asia/Kolkata")
    morning_clock = datetime(2026, 3, 16, 7, 0, tzinfo=ist)
    assert is_completed_business_day(date(2026, 3, 15), morning_clock) is True
    assert is_completed_business_day(date(2026, 3, 16), morning_clock) is False

    loaded = load_daily_inputs(
        rows=[
            {"store_id": "S01", "business_date": date(2026, 3, 15), "net_sales": 10000, "transactions": 50},
            {"store_id": "S01", "business_date": date(2026, 3, 16), "net_sales": 5000, "transactions": 25},
        ],
        target_date=date(2026, 3, 15),
        current_time=morning_clock,
    )
    assert len(loaded) == 1