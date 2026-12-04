
from datetime import date

from catalogue.catalogue import KPI_CATALOGUE
from catalogue.definition import KPIDefinition


def test_kpi_catalogue_contains_six_kpis():
    assert len(KPI_CATALOGUE) == 6



def test_conversion_rate_definition():
    kpi = next(
        item for item in KPI_CATALOGUE
        if item.kpi_id == "conversion_rate"
    )

    assert kpi.formula == "transactions / footfall"
    assert kpi.numerator_source == "transactions"
    assert kpi.denominator_source == "footfall"
    assert kpi.unit == "percentage"
    assert kpi.higher_is_better is True


def test_labour_percentage_is_lower_is_better():
    kpi = next(
        item for item in KPI_CATALOGUE
        if item.kpi_id == "labour_pct"
    )

    assert kpi.higher_is_better is False


def test_kpi_definition_creation():
    kpi = KPIDefinition(
        kpi_id="test_kpi",
        version=1,
        name="Test KPI",
        formula="a / b",
        numerator_source="a",
        denominator_source="b",
        unit="percentage",
        higher_is_better=True,
        owner="Test",
        effective_from=date(2026, 1, 1)
    )

    assert kpi.kpi_id == "test_kpi"
    assert kpi.version == 1
    assert kpi.effective_from == date(2026, 1, 1)
