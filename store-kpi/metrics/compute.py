
from dataclasses import dataclass
from datetime import datetime,date
from decimal import Decimal

from catalogue.catalogue import KPI_CATALOGUE
from catalogue.definition import KPIDefinition
from models.kpi_value import ComputedValues
from models.store_input import StoreDailyInput
from models.store import StoreMaster
from models.target import TargetPerDateFormat


@dataclass
class KPIResult:
    store_id: str
    business_date: object
    kpi_id: str
    kpi_version: int
    value: Decimal | None
    status: str


def compute_kpi(
    raw_input: StoreDailyInput,
    store: StoreMaster,
    kpi: KPIDefinition,
    target_value: Decimal | None
) -> KPIResult:

    # Step 1: Identify the available inputs from both objects
    sources = {
        "net_sales": raw_input.net_sales,
        "transactions": raw_input.transactions,
        "footfall": raw_input.footfall,
        "labour_cost": raw_input.labour_cost,
        "shrink_value": raw_input.shrink_value,
        "active_skus": raw_input.active_skus,
        "in_stock_skus": raw_input.in_stock_skus,
        "selling_area_sqft": store.selling_area_sqft,
    }

    required_inputs = [kpi.numerator_source, kpi.denominator_source]

    # Step 2: Check for missing inputs
    for source in required_inputs:

        value = sources.get(source)

        if value is None:
            return KPIResult(
                store_id=raw_input.store_id,
                business_date=raw_input.business_date,
                kpi_id=kpi.kpi_id,
                kpi_version=kpi.version,
                value=None,
                status="missing"
            )

        # Check completeness flag if provided
        if raw_input.completeness_flag.get(source) is False:
            return KPIResult(
                store_id=raw_input.store_id,
                business_date=raw_input.business_date,
                kpi_id=kpi.kpi_id,
                kpi_version=kpi.version,
                value=None,
                status="missing"
            )

    # Step 3: Calculate KPI using its formula
    numerator = Decimal(str(sources[kpi.numerator_source]))
    denominator = Decimal(str(sources[kpi.denominator_source]))

    if denominator == 0:
        raise ValueError("KPI denominator cannot be zero")

    value = numerator / denominator

    # Percentage-based KPIs
    if kpi.unit == "percentage":
        value = value * Decimal("100")

    # Step 4: Check target availability
    if target_value is None:
        return KPIResult(
            store_id=raw_input.store_id,
            business_date=raw_input.business_date,
            kpi_id=kpi.kpi_id,
            kpi_version=kpi.version,
            value=value,
            status="missing"
        )

    # Step 5: Calculate attainment
    if target_value <= 0 or value < 0:
        raise ValueError("Invalid KPI value or target")

    if kpi.higher_is_better:
        attainment = value / target_value
    else:
        if value == 0:
            attainment = Decimal("Infinity")
        else:
            attainment = target_value / value

    # Step 6: Determine KPI status (R-02)
    if attainment >= Decimal("0.98"):
        status = "on_track"
    elif attainment >= Decimal("0.90"):
        status = "watch"
    else:
        status = "off_track"

    # Step 7: Return result
    return KPIResult(
        store_id=raw_input.store_id,
        business_date=raw_input.business_date,
        kpi_id=kpi.kpi_id,
        kpi_version=kpi.version,
        value=value,
        status=status
    )

if __name__ == "__main__":

    # 1. Create StoreDailyInput object
    raw_input = StoreDailyInput(
        store_id="S001",
        business_date=date(2026, 12, 2),
        net_sales=Decimal("50000"),
        transactions=200,
        footfall=500,
        labour_cost=Decimal("6250"),
        shrink_value=Decimal("500"),
        active_skus=1000,
        in_stock_skus=950,
        completeness_flag={
            "net_sales": True,
            "transactions": True,
            "footfall": True,
            "labour_cost": True,
            "shrink_value": True,
            "active_skus": True,
            "in_stock_skus": True
        }
    )

    # 2. Create StoreMaster object
    store = StoreMaster(
        store_id="S001",
        format="Medium",
        selling_area_sqft=2500,
        region="Kerala",
        opened_on=date(2023, 9, 15)
    )

    # 3. Get KPI definition from the catalogue
    kpi = next(
        kpi for kpi in KPI_CATALOGUE
        if kpi.kpi_id == "conversion_rate"
    )

    # 4. Create a target object
    target = TargetPerDateFormat(
        format=store.format,
        month=date(raw_input.business_date.year, raw_input.business_date.month, 1),
        kpi_id=kpi.kpi_id,
        target_value=Decimal("40")
    )

    # 5. Call compute_kpi()
    result = compute_kpi(
        raw_input=raw_input,
        store=store,
        kpi=kpi,
        target_value=target.target_value
    )

    # 6. Create and print a ComputedValues object from the result
    computed_value = ComputedValues(
        store_id=result.store_id,
        business_date=result.business_date,
        kpi_id=result.kpi_id,
        kpi_version=result.kpi_version,
        value=result.value,
        status=result.status,
        computed_at=datetime.now()
    )

    print("ComputedValues object:")
    print(computed_value)
