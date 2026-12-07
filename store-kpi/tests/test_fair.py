
import pytest
from datetime import date, datetime

from comparison.fair import calculate_fair_comparison
from comparison.exceptions import InsufficientStoresError

from catalogue.store import Store
from catalogue.kpi_value import KPIValue


@pytest.fixture
def stores():
    return [
        Store("S001", "Supermarket", 1500, "North", date(2020, 1, 1)),
        Store("S002", "Supermarket", 2000, "North", date(2020, 1, 1)),
        Store("S003", "Supermarket", 1800, "South", date(2020, 1, 1))
    ]


@pytest.fixture
def kpi_values():
    business_date = date(2026, 12, 2)
    computed_at = datetime(2026, 12, 3, 10, 0)

    return [
        KPIValue("S001", business_date, "KPI006", 1, 100, "on_track", computed_at),
        KPIValue("S002", business_date, "KPI006", 1, 120, "on_track", computed_at),
        KPIValue("S003", business_date, "KPI006", 1, 140, "on_track", computed_at)
    ]


# T-07: Fair comparison
def test_calculate_fair_comparison(stores, kpi_values):

    result = calculate_fair_comparison(
        stores,
        kpi_values,
        "KPI006",
        date(2026, 12, 2)
    )

    # Median = 120
    assert result["S001"]["format_median"] == 120
    assert result["S001"]["comparison_index"] == pytest.approx(83.33)

    assert result["S002"]["comparison_index"] == 100
    assert result["S003"]["comparison_index"] == pytest.approx(116.67)


# Only the requested KPI should be considered
def test_ignore_other_kpis(stores, kpi_values):

    result = calculate_fair_comparison(
        stores,
        kpi_values,
        "KPI999",
        date(2026, 12, 2)
    )

    assert result == {}


# Ignore KPI values from other business dates
def test_ignore_other_business_dates(stores, kpi_values):

    result = calculate_fair_comparison(
        stores,
        kpi_values,
        "KPI006",
        date(2026, 12, 3)
    )

    assert result == {}


# Ignore missing KPI values
def test_ignore_missing_kpi_values(stores, kpi_values):

    kpi_values[0].value = None

    result = calculate_fair_comparison(
        stores,
        kpi_values,
        "KPI006",
        date(2026, 12, 2)
    )

    assert "S001" not in result


# Minimum number of stores required
def test_insufficient_stores(stores, kpi_values):

    with pytest.raises(InsufficientStoresError):
        calculate_fair_comparison(
            stores[:2],
            kpi_values[:2],
            "KPI006",
            date(2026, 12, 2)
        )


# Stores without KPI values should not appear
def test_store_without_kpi_value(stores, kpi_values):

    kpi_values.pop(0)

    result = calculate_fair_comparison(
        stores,
        kpi_values,
        "KPI006",
        date(2026, 12, 2)
    )

    assert "S001" not in result
