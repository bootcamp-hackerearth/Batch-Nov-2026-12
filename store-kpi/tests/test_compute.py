
from datetime import date

import pytest

from metrics.compute import compute_kpi
from catalogue.catalogue import KPI_CATALOGUE
from models.store import StoreMaster
from models.store_input import StoreDailyInput
from models.target import TargetPerDateFormat


BUSINESS_DATE = date(2026, 12, 2)


@pytest.fixture
def store():
    return StoreMaster(
        "S001",
        "Medium",
        2500,
        "Kerala",
        date(2023, 1, 1)
    )


@pytest.fixture
def raw_input():
    return StoreDailyInput(
        "S001",
        BUSINESS_DATE,
        50000,
        200,
        500,
        6250,
        500,
        1000,
        950
    )


@pytest.fixture
def targets():
    return [
        TargetPerDateFormat(
            "Medium",
            date(2026, 12, 1),
            "conversion_rate",
            40.0
        ),
        TargetPerDateFormat(
            "Medium",
            date(2026, 12, 1),
            "labour_pct",
            12.5
        )
    ]


def get_kpi(kpi_id):
    return next(
        item for item in KPI_CATALOGUE
        if item.kpi_id == kpi_id
    )


def test_compute_conversion_rate(
    raw_input, store, targets
):
    result = compute_kpi(
        raw_input,
        store,
        get_kpi("conversion_rate"),
        targets
    )

    assert result.value == 40.0
    assert result.kpi_id == "conversion_rate"
    assert result.status == "on_track"


def test_compute_labour_percentage(
    raw_input, store, targets
):
    result = compute_kpi(
        raw_input,
        store,
        get_kpi("labour_pct"),
        targets
    )

    assert result.value == 12.5
    assert result.status == "on_track"


def test_missing_required_input(
    store, targets
):
    raw = StoreDailyInput(
        "S001",
        BUSINESS_DATE,
        50000,
        None,
        500,
        6250,
        500,
        1000,
        950
    )

    result = compute_kpi(
        raw,
        store,
        get_kpi("conversion_rate"),
        targets
    )

    assert result.value is None
    assert result.status == "missing"


def test_missing_target(
    raw_input, store
):
    result = compute_kpi(
        raw_input,
        store,
        get_kpi("conversion_rate"),
        []
    )

    assert result.value == 40.0
    assert result.status == "missing"


def test_zero_denominator_raises_error(
    store, targets
):
    raw = StoreDailyInput(
        "S001",
        BUSINESS_DATE,
        50000,
        200,
        0,
        6250,
        500,
        1000,
        950
    )

    with pytest.raises(
        ValueError,
        match="KPI denominator cannot be zero"
    ):
        compute_kpi(
            raw,
            store,
            get_kpi("conversion_rate"),
            targets
        )


def test_missing_store_area():
    store = StoreMaster(
        "S001",
        "Medium",
        None,
        "Kerala",
        date(2023, 1, 1)
    )

    raw = StoreDailyInput(
        "S001",
        BUSINESS_DATE,
        50000,
        200,
        500,
        6250,
        500,
        1000,
        950
    )

    result = compute_kpi(
        raw,
        store,
        get_kpi("sales_per_sqft"),
        []
    )

    assert result.value is None
    assert result.status == "missing"


def test_invalid_zero_target(
    raw_input, store
):
    invalid_targets = [
        TargetPerDateFormat(
            "Medium",
            date(2026, 12, 1),
            "conversion_rate",
            0
        )
    ]

    with pytest.raises(
        ValueError,
        match="Invalid KPI value or target"
    ):
        compute_kpi(
            raw_input,
            store,
            get_kpi("conversion_rate"),
            invalid_targets
        )
