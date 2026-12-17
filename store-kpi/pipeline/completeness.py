
def set_completeness_flag(raw_data: dict) -> dict:

    source_mapping = {
        "pos": "transactions",
        "labour": "labour_cost",
        "footfall": "footfall",
        "inventory": "in_stock_skus"
    }

    completeness = {}

    for field, value in raw_data.items():

        source_name = source_mapping.get(field, field)

        completeness[source_name] = value is not None

    return completeness
