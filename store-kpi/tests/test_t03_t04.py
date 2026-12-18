
import pytest

from config import Config
from metrics.status import calculate_kpi_status


def test_t03_status_higher_is_better():

    off_status = calculate_kpi_status(
        value=50.0,
        target_value=100.0,
        higher_is_better=True,
    )

    watch_status = calculate_kpi_status(
        value=95.0,
        target_value=100.0,
        higher_is_better=True,
    )

    on_track_status = calculate_kpi_status(
        value=100.0,
        target_value=100.0,
        higher_is_better=True,
    )

    assert off_status == "OFF_TRACK"
    assert watch_status == "WATCH"
    assert on_track_status == "ON_TRACK"

    assert Config.ON_TRACK_PCT >= Config.WATCH_PCT


def test_t04_status_lower_is_better():

    on_track_status = calculate_kpi_status(
        value=8.0,
        target_value=10.0,
        higher_is_better=False,
    )

    watch_status = calculate_kpi_status(
        value=10.5,
        target_value=10.0,
        higher_is_better=False,
    )

    off_status = calculate_kpi_status(
        value=12.0,
        target_value=10.0,
        higher_is_better=False,
    )

    assert on_track_status == "ON_TRACK"
    assert watch_status == "WATCH"
    assert off_status == "OFF_TRACK"


def test_t03_t04_zero_edge_cases():

    with pytest.raises(
        ValueError,
        match="Target value must be greater than zero"
    ):
        calculate_kpi_status(
            value=10.0,
            target_value=0.0,
            higher_is_better=True,
        )

    with pytest.raises(
        ValueError,
        match="Target value must be greater than zero"
    ):
        calculate_kpi_status(
            value=10.0,
            target_value=-10.0,
            higher_is_better=True,
        )


def test_lower_is_better_actual_zero():

    status = calculate_kpi_status(
        value=0.0,
        target_value=10.0,
        higher_is_better=False,
    )

    assert status == "ON_TRACK"
