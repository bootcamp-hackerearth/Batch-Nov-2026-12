
from datetime import datetime,date
from models.custom_exception import IncompleteBusinessDayError

from catalogue.catalogue import KPI_CATALOGUE
from catalogue.definition import KPIDefinition
from metrics.status import calculate_kpi_status
from models.kpi_value import ComputedValues
from models.store_input import StoreDailyInput
from models.store import StoreMaster
from models.target import TargetPerDateFormat,get_target,TARGETS
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)

def compute_kpi(
    raw_input: StoreDailyInput,
    store: StoreMaster,
    kpi: KPIDefinition,
    targets: list[TargetPerDateFormat]
) -> ComputedValues:
    
    if raw_input.business_date >= date.today():
        raise IncompleteBusinessDayError(
            "Metrics can only be computed for completed business days"
        )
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

    # Step 2: Check completeness of required inputs
    for source in required_inputs:

        # Check whether the required input is marked as complete
        if source != "selling_area_sqft":
            is_complete = raw_input.completeness_flag.get(source, False)
        else:
            is_complete = store.selling_area_sqft is not None

        if not is_complete:
            return ComputedValues(
                store_id=raw_input.store_id,
                business_date=raw_input.business_date,
                kpi_id=kpi.kpi_id,
                kpi_version=kpi.version,
                value=None,
                status="missing",
                computed_at=datetime.now()
            )

        

    # Step 3: Calculate KPI using its formula
    numerator = float(sources[kpi.numerator_source])
    denominator = float(sources[kpi.denominator_source])

    if denominator == 0:
        raise ValueError("KPI denominator cannot be zero")

    value = numerator / denominator

    # Percentage-based KPIs
    if kpi.unit == "percentage":
        value = value * 100.0

    # Step 4: Find and check the matching target
    target_value = get_target(
        targets=targets,
        store_format=store.format,
        business_date=raw_input.business_date,
        kpi_id=kpi.kpi_id,
    )

    if target_value is None:
        return ComputedValues(
            store_id=raw_input.store_id,
            business_date=raw_input.business_date,
            kpi_id=kpi.kpi_id,
            kpi_version=kpi.version,
            value=value,
            status="missing",
            computed_at=datetime.now()
        )

    # Step 5: Calculate attainment
    if target_value <= 0 or value < 0:
        raise ValueError("Invalid KPI value or target")
    

    # Step 6: Determine KPI status (R-02)
    status = calculate_kpi_status(
        value=value,
        target_value=target_value,
        higher_is_better=kpi.higher_is_better,
    )

    # Step 7: Return result
    return ComputedValues(
        store_id=raw_input.store_id,
        business_date=raw_input.business_date,
        kpi_id=kpi.kpi_id,
        kpi_version=kpi.version,
        value=value,
        status=status,
        computed_at=datetime.now()
    )

if __name__ == "__main__":

    # 1. Create StoreDailyInput object
    raw_input = StoreDailyInput(
        store_id="S001",
        business_date=date(2026, 12, 3),
        net_sales=50000.0,
        transactions=20000,
        footfall=0,
        labour_cost=6250.0,
        shrink_value=500.0,
        active_skus=200,
        in_stock_skus=950,
        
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
    definition for definition in KPI_CATALOGUE
    if definition.kpi_id == "conversion_rate"
     )

    
    # 5. Call compute_kpi()
    try:
     result = compute_kpi(
        raw_input=raw_input,
        store=store,
        kpi=kpi,
        targets=TARGETS
     )
    except IncompleteBusinessDayError as error:
        logger.error("Cannot compute KPI: %s", error)
    except ValueError as e:
        logger.error("Invalid KPI computation: %s", e)
    else:
        # Print the ComputedValues object only when computation succeeded.
        print(result)
        print(f"Store ID: {result.store_id}")
        print(f"KPI ID: {result.kpi_id}")
        print(f"Version: {result.kpi_version}")
        print(f"Date: {result.business_date}")
        print(f"Value: {result.value}")
        print(f"Status: {result.status}")
        print(f"Computed At: {result.computed_at}")
