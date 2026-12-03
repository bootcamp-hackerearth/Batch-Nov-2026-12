def set_completeness_flag(raw_data: dict) -> dict:
    completeness = {}

    for field, value in raw_data.items():
        completeness[field] = value is not None

    return completeness