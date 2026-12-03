from config import ON_TRACK_PCT, WATCH_PCT


def calculate_kpi_status(
    value: float,
    target_value: float,
    higher_is_better: bool,
) -> str:
    if higher_is_better:
        attainment = value / target_value
    elif value == 0:
        attainment = float("inf")
    else:
        attainment = target_value / value

    if attainment >= ON_TRACK_PCT / 100:
        return "on_track"
    if attainment >= WATCH_PCT / 100:
        return "watch"
    return "off_track"
