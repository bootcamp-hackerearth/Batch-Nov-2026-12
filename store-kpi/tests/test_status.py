
import pytest

from metrics.status import calculate_kpi_status


def test_higher_is_better_on_track():
    result = calculate_kpi_status(
        value=100,
        target_value=100,
        higher_is_better=True
    )

    assert result == "on_track"


def test_higher_is_better_watch():
    result = calculate_kpi_status(
        value=95,
        target_value=100,
        higher_is_better=True
    )

    assert result == "watch"


def test_higher_is_better_off_track():
    result = calculate_kpi_status(
        value=85,
        target_value=100,
        higher_is_better=True
    )

    assert result == "off_track"


def test_lower_is_better_on_track():
    result = calculate_kpi_status(
        value=10,
        target_value=10,
        higher_is_better=False
    )

    assert result == "on_track"


def test_lower_is_better_watch():
    result = calculate_kpi_status(
        value=10.5,
        target_value=10,
        higher_is_better=False
    )

    assert result == "watch"


def test_lower_is_better_off_track():
    result = calculate_kpi_status(
        value=12,
        target_value=10,
        higher_is_better=False
    )

    assert result == "off_track"


def test_zero_value_for_lower_is_better():
    result = calculate_kpi_status(
        value=0,
        target_value=10,
        higher_is_better=False
    )

    assert result == "on_track"
