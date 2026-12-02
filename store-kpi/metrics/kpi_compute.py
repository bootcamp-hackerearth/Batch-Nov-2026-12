def compute_kpi_value(numerator, denominator, multiplier=1):
    if numerator is None or denominator is None:
        return None

    if denominator == 0:
        return None

    return (numerator / denominator) * multiplier


def compute_store_kpis(
    net_sales,
    transactions,
    footfall,
    labour_cost,
    shrink_value,
    active_skus,
    in_stock_skus,
    selling_area_sqft
):
    inputs = [
        net_sales,
        transactions,
        footfall,
        labour_cost,
        shrink_value,
        active_skus,
        in_stock_skus,
        selling_area_sqft
    ]

    if any(value is None for value in inputs):
        return None

    return {
        "conversion_rate": compute_kpi_value(transactions, footfall),
        "avg_transaction_value": compute_kpi_value(net_sales, transactions),
        "labour_pct": compute_kpi_value(labour_cost, net_sales, 100),
        "shrink_pct": compute_kpi_value(shrink_value, net_sales, 100),
        "in_stock_rate": compute_kpi_value(in_stock_skus, active_skus),
        "sales_per_sqft": compute_kpi_value(net_sales, selling_area_sqft)
    }