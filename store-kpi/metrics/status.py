from config import ON_TRACK_PCT, WATCH_PCT
from math import inf

def _determine_status(value: float, target_value: float, higher_is_better: bool) -> str:
    """R-02: on_track >= 98%, watch 90 to 97.99%, off_track below 90%."""
    if target_value <= 0:
        raise ValueError("Target value must be greater than zero")

    if higher_is_better:
        achievement = value / target_value * 100
    else:
        achievement = inf if value == 0 else target_value / value * 100

    if achievement >= ON_TRACK_PCT:
        return "on_track"
    if achievement >= WATCH_PCT:
        return "watch"
    return "off_track"