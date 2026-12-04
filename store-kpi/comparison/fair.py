from statistics import median
from config import MIN_FORMAT_STORES


def calculate_format_index(store_value, format_values, format_store_count=None):

    if format_store_count is None:
        format_store_count = len(format_values)

    if format_store_count < MIN_FORMAT_STORES:
        raise ValueError("Not enough stores for fair comparison")

    if store_value is None:
        return None

    valid_values = [
        value for value in format_values
        if value is not None
    ]

    if not valid_values:
        return None

    format_median = median(valid_values)

    if format_median == 0:
        return None

    return (store_value / format_median) * 100