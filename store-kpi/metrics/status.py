from config import ON_TRACK_PCT, WATCH_PCT
from math import inf

# Enforce business requirement R-02
def _determine_status(value: float, target_value: float, higher_is_better: bool) -> str:
    """R-02: on_track >= 98%, watch 90 to 97.99%, off_track below 90%."""
    target_value = float(target_value)
    if target_value <= 0:
        raise ValueError("Target value must be greater than zero")

    if higher_is_better:
        achievement = float(value) / float(target_value) * 100
    else:
        achievement = inf if value == 0 else target_value / value * 100

    if achievement >= ON_TRACK_PCT:
        return "on_track"
    if achievement >= WATCH_PCT:
        return "watch"
    return "off_track"

if __name__ == "__main__":

    # Higher-is-better KPI
    print(_determine_status(100, 100, True))  
    print(_determine_status(95, 100, True))   
    print(_determine_status(85, 100, True))   #

    # Lower-is-better KPI
    print(_determine_status(8, 8, False))     
    print(_determine_status(8.5, 8, False))   
    print(_determine_status(10, 8, False))    

    # Zero value for lower-is-better KPI
    print(_determine_status(0, 8, False))     

    # Invalid values
    try:
        _determine_status(100, 0, True)
    except ValueError as e:
        print("Caught error:", e)

    try:
        _determine_status(-5, 100, True)
    except ValueError as e:
        print("Caught error:", e)