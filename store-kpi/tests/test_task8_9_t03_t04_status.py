import pytest

from config import ON_TRACK_PCT, WATCH_PCT
from metrics.status import evaluate_status


def test_t03_status_higher_is_better():
    # Higher actual increases attainment -> moves from off_track -> watch -> on_track
    off_status = evaluate_status(
        actual=50.0,
        target=100.0,
        higher_is_better=True,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    watch_status = evaluate_status(
        actual=85.0,
        target=100.0,
        higher_is_better=True,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    on_track_status = evaluate_status(
        actual=100.0,
        target=100.0,
        higher_is_better=True,
        on_track_pct=95.0,
        watch_pct=80.0,
    )

    assert off_status == "off_track"
    assert watch_status == "watch"
    assert on_track_status == "on_track"
    assert ON_TRACK_PCT >= WATCH_PCT


def test_t04_status_lower_is_better():
    # Lower actual (e.g., labour % or defect rate) increases attainment -> better status
    on_track_status = evaluate_status(
        actual=8.0,
        target=10.0,
        higher_is_better=False,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    watch_status = evaluate_status(
        actual=12.0,
        target=10.0,
        higher_is_better=False,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    off_status = evaluate_status(
        actual=15.0,
        target=10.0,
        higher_is_better=False,
        on_track_pct=95.0,
        watch_pct=80.0,
    )

    assert on_track_status == "on_track"  # 100 * (10 / 8) = 125.0%
    assert watch_status == "watch"        # 100 * (10 / 12) = 83.33%
    assert off_status == "off_track"      # 100 * (10 / 15) = 66.67%


def test_t03_t04_zero_edge_cases():
    with pytest.raises(ValueError, match="Target cannot be 0"):
        evaluate_status(actual=10.0, target=0.0, higher_is_better=True)

    with pytest.raises(ValueError, match="Actual cannot be 0"):
        evaluate_status(actual=0.0, target=10.0, higher_is_better=False)