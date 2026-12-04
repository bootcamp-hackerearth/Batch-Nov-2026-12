
from datetime import date

from models.target import (
    TargetPerDateFormat,
    get_target
)


def sample_targets():
    return [
        TargetPerDateFormat(
            "Medium",
            date(2026, 12, 1),
            "conversion_rate",
            40.0
        ),
        TargetPerDateFormat(
            "Large",
            date(2026, 12, 1),
            "conversion_rate",
            45.0
        )
    ]


def test_get_target_success():
    result = get_target(
        sample_targets(),
        "Medium",
        date(2026, 12, 15),
        "conversion_rate"
    )

    assert result == 40.0


def test_get_target_different_format():
    result = get_target(
        sample_targets(),
        "Large",
        date(2026, 12, 15),
        "conversion_rate"
    )

    assert result == 45.0


def test_get_target_wrong_month():
    result = get_target(
        sample_targets(),
        "Medium",
        date(2027, 1, 15),
        "conversion_rate"
    )

    assert result is None


def test_get_target_undefined_kpi():
    result = get_target(
        sample_targets(),
        "Medium",
        date(2026, 12, 15),
        "sales_per_sqft"
    )

    assert result is None


def test_get_target_empty_list():
    result = get_target(
        [],
        "Medium",
        date(2026, 12, 15),
        "conversion_rate"
    )

    assert result is None
