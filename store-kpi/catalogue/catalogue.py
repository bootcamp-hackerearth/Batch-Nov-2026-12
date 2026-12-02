from datetime import date
from catalogue.definition import KPIDefinition
KPI_CATALOGUE = [

    KPIDefinition(
        kpi_id="sales_per_sqft",
        version=1,
        name="Sales Per Square Foot",
        formula="net_sales / selling_area_sqft",
        numerator_source="net_sales",
        denominator_source="selling_area_sqft",
        unit="currency/sqft",
        higher_is_better=True,
        owner="TBD",
        effective_from=date(2026, 11, 11)
    ),

    KPIDefinition(
        kpi_id="conversion_rate",
        version=1,
        name="Conversion Rate",
        formula="transactions / footfall",
        numerator_source="transactions",
        denominator_source="footfall",
        unit="percentage",
        higher_is_better=True,
        owner="TBD",
        effective_from=date(2026, 11, 11)
    ),

    KPIDefinition(
        kpi_id="avg_transaction_value",
        version=1,
        name="Average Transaction Value",
        formula="net_sales / transactions",
        numerator_source="net_sales",
        denominator_source="transactions",
        unit="currency",
        higher_is_better=True,
        owner="TBD",
        effective_from=date(2026, 11, 11)
    ),

    KPIDefinition(
        kpi_id="shrink_pct",
        version=1,
        name="Shrink Percentage",
        formula="(shrink_value / net_sales) * 100",
        numerator_source="shrink_value",
        denominator_source="net_sales",
        unit="percentage",
        higher_is_better=False,
        owner="TBD",
        effective_from=date(2026, 11, 11)
    ),

    KPIDefinition(
        kpi_id="labour_pct",
        version=1,
        name="Labour Percentage",
        formula="(labour_cost / net_sales) * 100",
        numerator_source="labour_cost",
        denominator_source="net_sales",
        unit="percentage",
        higher_is_better=False,
        owner="TBD",
        effective_from=date(2026, 11, 11)
    ),

    KPIDefinition(
        kpi_id="in_stock_rate",
        version=1,
        name="In Stock Rate",
        formula="(in_stock_skus / active_skus) * 100",
        numerator_source="in_stock_skus",
        denominator_source="active_skus",
        unit="percentage",
        higher_is_better=True,
        owner="TBD",
        effective_from=date(2026, 11, 11)
    )

]
if __name__ == "__main__":
    kpi = KPI_CATALOGUE[0]

    print("KPI ID:", kpi.kpi_id)
    print("Name:", kpi.name)
    print("Formula:", kpi.formula)
    print("Numerator:", kpi.numerator_source)
    print("Denominator:", kpi.denominator_source)
    print("Unit:", kpi.unit)
    print("Higher is better:", kpi.higher_is_better)
    print("Owner:", kpi.owner)
    print("Version:", kpi.version)
    print("Effective from:", kpi.effective_from)