
from datetime import date, datetime

from models.custom_exception import IncompleteBusinessDayError
from models.kpi_value import ComputedValues
from metrics.status import calculate_kpi_status


def compute_kpi(
    raw_input,
    store,
    kpi,
    targets
) -> ComputedValues:
    """
    Compute one KPI using SQLAlchemy database model objects.

    Parameters:
        raw_input: StoreDailyInputModel object
        store: StoreModel object
        kpi: KPIDefinitionModel object
        targets: List of TargetModel objects

    Returns:
        ComputedValues object
    """

    # Step 1: Validate completed business day
    if raw_input.business_date >= date.today():
        raise IncompleteBusinessDayError(
            "Metrics can only be computed for completed business days"
        )

    # Step 2: Identify available inputs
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

    # Step 3: Check required input completeness
    required_inputs = [
        kpi.numerator_source,
        kpi.denominator_source
    ]

    completeness_flags = raw_input.completeness_flags or {}

    for source in required_inputs:

        if source not in sources:
            raise ValueError(
                f"Unknown KPI input source: {source}"
            )

        if source == "selling_area_sqft":
            is_complete = sources[source] is not None
        else:
            is_complete = (
                completeness_flags.get(source, False)
                and sources[source] is not None
            )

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

    # Step 4: Calculate KPI value
    numerator = float(sources[kpi.numerator_source])
    denominator = float(sources[kpi.denominator_source])

    if denominator == 0:
        raise ValueError(
            "KPI denominator cannot be zero"
        )

    value = numerator / denominator

    if kpi.unit == "percentage":
        value *= 100.0

    # Step 5: Find matching database target
    target_value = None

    for target in targets:

        if (
            target.format == store.format
            and target.month.year == raw_input.business_date.year
            and target.month.month == raw_input.business_date.month
            and target.kpi_id == kpi.kpi_id
        ):
            target_value = float(target.target_value)
            break

    # Step 6: Handle missing target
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

    # Step 7: Validate KPI value and target
    if target_value <= 0 or value < 0:
        raise ValueError(
            "Invalid KPI value or target"
        )

    # Step 8: Calculate KPI status
    status = calculate_kpi_status(
        value=value,
        target_value=target_value,
        higher_is_better=kpi.higher_is_better
    )

    # Step 9: Return computed result
    return ComputedValues(
        store_id=raw_input.store_id,
        business_date=raw_input.business_date,
        kpi_id=kpi.kpi_id,
        kpi_version=kpi.version,
        value=value,
        status=status,
        computed_at=datetime.now()
    )
