from datetime import date

from catalogue.kpi_definition import KPIDefinition


KPI_CATALOGUE = [
    KPIDefinition(
        "CONV", 1, "Conversion Rate",
        "transactions / footfall",
        "transactions", "footfall",
        "ratio", True, "Operations", date(2026, 1, 1)
    ),

    KPIDefinition(
        "ATV", 1, "Average Transaction Value",
        "net_sales / transactions",
        "net_sales", "transactions",
        "currency", True, "Finance", date(2026, 1, 1)
    ),

    KPIDefinition(
        "LABOUR", 1, "Labour Percentage",
        "100 * labour_cost / net_sales",
        "labour_cost", "net_sales",
        "percentage", False, "HR", date(2026, 1, 1)
    ),

    KPIDefinition(
        "SHRINK", 1, "Shrink Percentage",
        "100 * shrink_value / net_sales",
        "shrink_value", "net_sales",
        "percentage", False, "Operations", date(2026, 1, 1)
    ),

    KPIDefinition(
        "STOCK", 1, "In-Stock Rate",
        "in_stock_skus / active_skus",
        "in_stock_skus", "active_skus",
        "ratio", True, "Inventory", date(2026, 1, 1)
    ),

    KPIDefinition(
        "SALES_SQFT", 1, "Sales per Square Foot",
        "net_sales / selling_area_sqft",
        "net_sales", "selling_area_sqft",
        "currency_per_sqft", True, "Finance", date(2026, 1, 1)
    )
]


def add_kpi_version(new_definition):
    for definition in KPI_CATALOGUE:
        if (
            definition.kpi_id == new_definition.kpi_id
            and definition.version == new_definition.version
        ):
            raise ValueError("This KPI version already exists")

    KPI_CATALOGUE.append(new_definition)


def get_kpi_definition(kpi_id, business_date):
    applicable_versions = [
        definition
        for definition in KPI_CATALOGUE
        if definition.kpi_id == kpi_id
        and definition.effective_from <= business_date
    ]

    if not applicable_versions:
        return None

    return max(
        applicable_versions,
        key=lambda definition: definition.effective_from
    )