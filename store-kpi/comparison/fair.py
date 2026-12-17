from statistics import median

from config import MIN_FORMAT_STORES


class InsufficientFormatPeersError(Exception):
    pass


def compute_fair_comparison_index(
    store_value: float,
    format_peer_values: list[float],
    min_format_stores: int = MIN_FORMAT_STORES,
) -> float:
    if len(format_peer_values) < min_format_stores:
        raise InsufficientFormatPeersError(
            f"Need at least {min_format_stores} stores in this format"
        )

    format_median = float(median(format_peer_values))
    if format_median == 0:
        raise ZeroDivisionError("Format median cannot be 0")

    return 100.0 * (store_value / format_median) 