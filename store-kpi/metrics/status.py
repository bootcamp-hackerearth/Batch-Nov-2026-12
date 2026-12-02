from config import ON_TRACK_PCT, WATCH_PCT


def calculate_attainment(value, target, higher_is_better):
    if value is None or target is None:
        return None
    if target == 0:
        return None
    if higher_is_better:
        return (value / target) * 100
    if value == 0:
        return None
    return (target / value) * 100


def get_target_status(attainment):
    if attainment is None:
        return "missing"
    if attainment >= ON_TRACK_PCT:
        return "on_track"
    if attainment >= WATCH_PCT:
        return "watch"
    return "below_target"