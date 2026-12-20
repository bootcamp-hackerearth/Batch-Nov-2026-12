import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import settings
from metrics.status import score_status


def test_t03_status_higher_is_better():
    # Higher actual increases attainment -> moves from off_track -> watch -> on_track
    off_status = score_status(
        actual=50.0,
        target=100.0,
        higher_is_better=True,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    watch_status = score_status(
        actual=85.0,
        target=100.0,
        higher_is_better=True,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    on_track_status = score_status(
        actual=100.0,
        target=100.0,
        higher_is_better=True,
        on_track_pct=95.0,
        watch_pct=80.0,
    )

    assert off_status == "OFF_TRACK"
    assert watch_status == "WATCH"
    assert on_track_status == "ON_TRACK"
    assert settings.ON_TRACK_PCT >= settings.WATCH_PCT


def test_t04_status_lower_is_better():
    # Lower actual (e.g., labour % or defect rate) increases attainment -> better status
    on_track_status = score_status(
        actual=8.0,
        target=10.0,
        higher_is_better=False,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    watch_status = score_status(
        actual=12.0,
        target=10.0,
        higher_is_better=False,
        on_track_pct=95.0,
        watch_pct=80.0,
    )
    off_status = score_status(
        actual=15.0,
        target=10.0,
        higher_is_better=False,
        on_track_pct=95.0,
        watch_pct=80.0,
    )

    assert on_track_status == "ON_TRACK"  # 100 * (10 / 8) = 125.0%
    assert watch_status == "WATCH"        # 100 * (10 / 12) = 83.33%
    assert off_status == "OFF_TRACK"      # 100 * (10 / 15) = 66.67%


def test_t03_t04_zero_edge_cases():
    assert score_status(actual=10.0, target=0.0, higher_is_better=True) == "NO_TARGET"
    assert score_status(actual=0.0, target=10.0, higher_is_better=False) == "NO_TARGET"