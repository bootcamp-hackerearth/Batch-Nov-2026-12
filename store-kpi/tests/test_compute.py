from metrics.compute import (compute_kpi, get_effective_definition, 
compute_store_kpis, _get_source_value, _is_missing)
from catalogue import KPIDefinition, StoreDailyInput, Store
from datetime import datetime, date
import pytest
from metrics.exceptions import *

@pytest.fixture
def daily_input():
    return  StoreDailyInput(
            store_id='S001', 
            business_date=date(2026, 12, 3), 
            net_sales=50000.0, 
            transactions=400, 
            footfall=1000, 
            labour_cost=50000.0, 
            shrink_value=500.0, 
            active_skus=1000, 
            in_stock_skus=950, 
            completeness_flags={'net_sales': True, 
                                'transactions': True, 
                                'footfall': True, 
                                'labour_cost': True, 
                                'shrink_value': True, 
                                'active_skus': True, 
                                'in_stock_skus': True}
        )

@pytest.fixture
def computed_at():
    return datetime(2026, 12, 4, 10, 0)

@pytest.fixture
def definition():
    return KPIDefinition(
        kpi_id="KPI001",
        name="Sales per Transaction",
        formula="net_sales / transactions",
        numerator_source="net_sales",
        denominator_source="transactions",
        unit="currency",
        owner="Finance",
        version=1,
        effective_from=date(2026, 1, 1),
        higher_is_better=True
    )

@pytest.fixture
def store():
    return Store("S001", "Supermarket", 5000, "North", date(2025, 12, 2))


def test_get_source_value(daily_input):    
    store = Store("S001", "Supermarket", 5000, "North", date(2025, 12, 2))

    assert _get_source_value("net_sales", daily_input, store) == 50000.0
    assert _get_source_value("footfall", daily_input, store) == 1000
    with pytest.raises(UnsupportedKPISource):
        _get_source_value("total_sales", daily_input, store)

# Returns True if value is missing and False if value is present
def test_is_missing(daily_input):
    assert _is_missing("net_sales", 50000, daily_input.completeness_flags) == False
    assert _is_missing("net_sales", 50000, {}) is True
    assert _is_missing("selling_area_sqft", 5000, {}) is False

def test_compute_kpi(definition, daily_input, store, computed_at):
    result = compute_kpi(definition, daily_input, store, computed_at)
    assert result.value == 125
    assert result.status in ("on_track", "watch", "off_track")
    assert result.store_id == "S001"
    assert result.kpi_id == "KPI001"


def test_compute_kpi_missing_input(definition, daily_input, store, computed_at):
    daily_input.net_sales = None
    result = compute_kpi(definition, daily_input, store, computed_at)
    assert result.value is None
    assert result.status == "no_data"


def test_compute_kpi_incomplete_feed(definition, daily_input, store, computed_at):
    daily_input.completeness_flags["net_sales"] = False
    result = compute_kpi(definition, daily_input, store, computed_at)
    assert result.value is None
    assert result.status == "no_data"


def test_compute_kpi_zero_denominator(definition, daily_input, store, computed_at):
    daily_input.transactions = 0
    result = compute_kpi(definition, daily_input, store, computed_at)
    assert result.value is None
    assert result.status == "no_data"


def test_compute_kpi_store_mismatch(definition, daily_input, computed_at):
    different_store = Store(
        "S002", "Supermarket", 5000, "North", date(2025, 12, 2)
    )
    with pytest.raises(StoreMismatchError):
        compute_kpi(definition, daily_input, different_store, computed_at)


def test_compute_kpi_future_definition(definition, daily_input, store, computed_at):
    definition.effective_from = date(2027, 1, 1)
    with pytest.raises(ValueError, match="not effective"):
        compute_kpi(definition, daily_input, store, computed_at)

def test_get_effective_definition():
    definitions = [
        KPIDefinition(
            kpi_id="KPI001",
            version=1,
            name="Sales",
            formula="net_sales / transactions",
            numerator_source="net_sales",
            denominator_source="transactions",
            unit="currency",
            higher_is_better=True,
            owner="Finance",
            effective_from=date(2025, 1, 1)
        ),
        KPIDefinition(
            kpi_id="KPI001",
            version=2,
            name="Sales",
            formula="net_sales / transactions",
            numerator_source="net_sales",
            denominator_source="transactions",
            unit="currency",
            higher_is_better=True,
            owner="Finance",
            effective_from=date(2026, 1, 1)
        )
    ]

    result = get_effective_definition(
        definitions,
        "KPI001",
        date(2026, 12, 3)
    )

    assert result.version == 2
    assert result.effective_from == date(2026, 1, 1)

def test_no_effective_definition(definition):
    with pytest.raises(ValueError, match="No effective definition"):
        get_effective_definition(
            [definition], "KPI001", date(2025, 1, 1)
        )

def test_compute_store_kpis(definition, daily_input, store, computed_at):
    results = compute_store_kpis(
        daily_input, store, [definition], computed_at
    )

    assert len(results) == 1
    assert results[0].kpi_id == "KPI001"
    assert results[0].value == 125


# T-01: Conversion rate
def test_conversion_rate(daily_input, store, computed_at):

    definition = KPIDefinition(
        kpi_id="KPI001",
        name="Conversion Rate",
        formula="transactions / footfall",
        numerator_source="transactions",
        denominator_source="footfall",
        unit="ratio",
        owner="Sales",
        version=1,
        effective_from=date(2026, 1, 1),
        higher_is_better=True
    )

    daily_input.transactions = 400
    daily_input.footfall = 1000

    result = compute_kpi(
        definition, daily_input, store, computed_at
    )

    assert result.value == pytest.approx(0.40)


# T-02: Labour percentage
def test_labour_percentage(daily_input, store, computed_at):

    definition = KPIDefinition(
        kpi_id="KPI003",
        name="Labour Percentage",
        formula="100 * labour_cost / net_sales",
        numerator_source="labour_cost",
        denominator_source="net_sales",
        unit="percentage",
        owner="Finance",
        version=1,
        effective_from=date(2026, 1, 1),
        higher_is_better=False
    )

    daily_input.labour_cost = 50000
    daily_input.net_sales = 400000

    result = compute_kpi(
        definition, daily_input, store, computed_at
    )

    assert result.value == pytest.approx(12.5)
