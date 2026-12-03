from config import ON_TRACK_PCT, WATCH_PCT


def evaluate_status(
    actual: float,
    target: float,
    higher_is_better: bool,
    on_track_pct: float = ON_TRACK_PCT,
    watch_pct: float = WATCH_PCT,
) -> str:
    if target == 0:
        raise ValueError("Target cannot be 0")

    if higher_is_better:
        attainment = 100.0 * (actual / target)
    else:
        if actual == 0:
            raise ValueError("Actual cannot be 0 for lower-is-better KPI")
        attainment = 100.0 * (target / actual)

    if attainment >= on_track_pct:
        return "on_track"
    if attainment >= watch_pct:
        return "watch"
    return "off_track"