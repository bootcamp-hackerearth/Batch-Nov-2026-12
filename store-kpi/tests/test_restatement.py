
import pytest
from datetime import date

from catalogue import create_restatement
from catalogue.kpi_definition import KPIDefinition


@pytest.fixture
def catalogue():
    return [
        KPIDefinition(
            kpi_id="KPI001",
            version=1,
            name="Conversion Rate",
            formula="transactions / footfall",
            numerator_source="transactions",
            denominator_source="footfall",
            unit="ratio",
            higher_is_better=True,
            owner="Operations",
            effective_from=date(2026, 1, 1)
        )
    ]


def test_create_restatement(catalogue):
    result = create_restatement(
        catalogue,
        "KPI001",
        "100 * transactions / footfall",
        date(2026, 12, 1)
    )

    assert result.version == 2
    assert len(catalogue) == 2


def test_old_version_is_preserved(catalogue):
    create_restatement(
        catalogue,
        "KPI001",
        "100 * transactions / footfall",
        date(2026, 12, 1)
    )

    assert catalogue[0].version == 1
    assert catalogue[0].formula == "transactions / footfall"


def test_same_formula(catalogue):
    with pytest.raises(ValueError):
        create_restatement(
            catalogue,
            "KPI001",
            "transactions / footfall",
            date(2026, 12, 1)
        )


def test_invalid_effective_date(catalogue):
    with pytest.raises(ValueError):
        create_restatement(
            catalogue,
            "KPI001",
            "100 * transactions / footfall",
            date(2025, 12, 1)
        )


def test_invalid_kpi_id(catalogue):
    with pytest.raises(ValueError):
        create_restatement(
            catalogue,
            "KPI999",
            "new_formula",
            date(2026, 12, 1)
        )
