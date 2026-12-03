KPI_REQUIRED_FIELDS = {
    "sales_per_sqft": ["net_sales", "selling_area_sqft"],
    "conversion_rate": ["transactions", "footfall"],
    "avg_transaction_value": ["net_sales", "transactions"],
    "units_per_transaction": ["units_sold", "transactions"],
    "labour_pct": ["labour_cost", "net_sales"],
    "shrink_pct": ["shrink_value", "net_sales"],
    "in_stock_rate": ["in_stock_skus", "active_skus"],
}


def find_missing_inputs(kpi_id: str, data: dict, completeness_flags: dict | None = None) -> list[str]:
    if kpi_id not in KPI_REQUIRED_FIELDS:
        raise KeyError(f"Unknown KPI: {kpi_id}")

    required_fields = KPI_REQUIRED_FIELDS[kpi_id]
    flags = completeness_flags or {}
    missing = []

    for field in required_fields:
        if flags.get(field) is False or data.get(field) is None:
            missing.append(field)

    return missing