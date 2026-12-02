from datetime import date
from catalogue.kpi_definition import KPIDefinition

KPI_CATALOGUE = [
    KPIDefinition(
        kpi_id="conversion_rate", version=1, name="Conversion Rate",
        formula="transactions / footfall",
        numerator_source="transactions", denominator_source="footfall",
        unit="ratio", higher_is_better=True,
        owner="Store Operations", effective_from=date(2026, 1, 1),
    ),
    KPIDefinition(
        kpi_id="avg_transaction_value", version=1, name="Average Transaction Value",
        formula="net_sales / transactions",
        numerator_source="net_sales", denominator_source="transactions",
        unit="currency", higher_is_better=True,
        owner="Store Operations", effective_from=date(2026, 1, 1),
    ),
    KPIDefinition(
        kpi_id="labour_pct", version=1, name="Labour Percentage",
        formula="100 * labour_cost / net_sales",
        numerator_source="labour_cost", denominator_source="net_sales",
        unit="percent", higher_is_better=False,
        owner="Store Operations", effective_from=date(2026, 1, 1),
    ),
    KPIDefinition(
        kpi_id="shrink_pct", version=1, name="Shrink Percentage",
        formula="100 * shrink_value / net_sales",
        numerator_source="shrink_value", denominator_source="net_sales",
        unit="percent", higher_is_better=False,
        owner="Store Operations", effective_from=date(2026, 1, 1),
    ),
    KPIDefinition(
        kpi_id="in_stock_rate", version=1, name="In-Stock Rate",
        formula="in_stock_skus / active_skus",
        numerator_source="in_stock_skus", denominator_source="active_skus",
        unit="ratio", higher_is_better=True,
        owner="Store Operations", effective_from=date(2026, 1, 1),
    ),
    KPIDefinition(
        kpi_id="sales_per_sqft", version=1, name="Sales per Square Foot",
        formula="net_sales / selling_area_sqft",
        numerator_source="net_sales", denominator_source="selling_area_sqft",
        unit="currency_per_sqft", higher_is_better=True,
        owner="Store Operations", effective_from=date(2026, 1, 1),
    ),
]