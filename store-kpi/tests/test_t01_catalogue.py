from datetime import date
import pytest
from catalogue import (
    CatalogueGovernanceError,
    KPIDefinition,
    KPICatalogue,
    create_standard_catalogue,
)
#3

def test_kpi_definition_validation_and_serialization() -> None:
    defn = KPIDefinition(
        kpi_id="NET_SALES",
        name="Net Sales",
        formula="net_sales",
        numerator_source="net_sales",
        denominator_source=None,
        unit="INR",
        owner="Finance",
        version=1,
        effective_from=date(2026, 1, 1),
    )
    assert defn.covers_date(date(2026, 1, 1)) is True
    assert defn.covers_date(date(2025, 12, 31)) is False
    assert defn.serialize()["effective_from"] == "2026-01-01"

    closed = defn.close_on(date(2026, 6, 30))
    assert closed.covers_date(date(2026, 6, 30)) is True
    assert closed.covers_date(date(2026, 7, 1)) is False

    with pytest.raises(CatalogueGovernanceError):
        KPIDefinition("", "Name", "x", "x", None, "INR", "Owner", 1, date(2026, 1, 1))

    with pytest.raises(CatalogueGovernanceError):
        KPIDefinition("K1", "Name", "x", "x", None, "INR", "Owner", 0, date(2026, 1, 1))

    with pytest.raises(CatalogueGovernanceError):
        KPIDefinition(
            "K1", "Name", "x", "x", None, "INR", "Owner", 1,
            date(2026, 5, 1), effective_to=date(2026, 4, 30)
        )


def test_catalogue_lookup_and_collision_guards() -> None:
    cat = create_standard_catalogue(date(2026, 1, 1))
    active = cat.active_definitions(date(2026, 12, 1))
    assert len(active) == 7
    assert cat.resolve_for_date("CONVERSION_RATE", date(2026, 12, 1)) is not None
    assert cat.resolve_for_date("UNKNOWN_KPI", date(2026, 12, 1)) is None

    duplicate = KPIDefinition(
        "NET_SALES", "Net Sales", "net_sales", "net_sales", None, "INR", "Finance", 1, date(2026, 1, 1)
    )
    with pytest.raises(CatalogueGovernanceError):
        cat.add_definition(duplicate)

    overlapping_v2 = KPIDefinition(
        "NET_SALES", "Net Sales", "net_sales", "net_sales", None, "INR", "Finance", 2, date(2026, 6, 1)
    )
    with pytest.raises(CatalogueGovernanceError):
        cat.add_definition(overlapping_v2)


def test_catalogue_supersede_version_history() -> None:
    cat = create_standard_catalogue(date(2026, 1, 1))
    v2 = cat.supersede(
        kpi_id="NET_SALES",
        formula="net_sales * 0.98",
        numerator_source="net_sales",
        denominator_source=None,
        effective_from=date(2026, 7, 1),
        owner="Head Office",
    )
    assert v2.version == 2
    assert len(cat.history("NET_SALES")) == 2

    resolved_v1 = cat.resolve_for_date("NET_SALES", date(2026, 6, 30))
    resolved_v2 = cat.resolve_for_date("NET_SALES", date(2026, 7, 1))
    assert resolved_v1 is not None
    assert resolved_v2 is not None
    assert resolved_v1.version == 1
    assert resolved_v2.version == 2