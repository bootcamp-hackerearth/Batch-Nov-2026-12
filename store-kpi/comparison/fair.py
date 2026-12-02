from statistics import median
from config import MIN_FORMAT_STORES


def calculate_format_index(store_value, format_values):
    if store_value is None:
        return None

    valid_values = [
        value for value in format_values
        if value is not None
    ]

    if len(valid_values) < MIN_FORMAT_STORES:
        raise ValueError("Not enough stores for fair comparison")

    format_median = median(valid_values)

    if format_median == 0:
        return None

    return (store_value / format_median) * 100