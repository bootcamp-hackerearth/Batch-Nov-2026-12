from datetime import date
from sqlalchemy import select

from app.models.kpi_definition import KPIDefinitionModel
from app.models.store import StoreModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.target import TargetModel

from metrics.exceptions import UnsupportedKPISource, StoreMismatchError
from metrics.status import _determine_status


# Maps each daily input field to its completeness flag.
COMPLETENESS_FLAGS = {
    "net_sales": "net_sales",
    "transactions": "transactions",
    "footfall": "footfall",
    "labour_cost": "labour",
    "shrink_value": "stock",
    "active_skus": "stock",
    "in_stock_skus": "stock",
}


def _get_source_value(source, daily_input, store):
    """Get a source value from the daily input or store master."""

    if source == "selling_area_sqft":
        return store.selling_area_sqft

    if source not in COMPLETENESS_FLAGS:
        raise UnsupportedKPISource(f"Unsupported KPI source: {source}")

    return getattr(daily_input, source)


def _is_missing(source, value, completeness_flags):
    """Check whether a required source value is missing."""

    if value is None:
        return True

    if source == "selling_area_sqft":
        return False

    flag = COMPLETENESS_FLAGS[source]

    return completeness_flags.get(flag) is not True


def _missing_result(definition, daily_input, computed_at):
    """Return a KPI result when required data is missing."""

    return {
        "store_id": daily_input.store_id,
        "business_date": daily_input.business_date,
        "kpi_id": definition.kpi_id,
        "kpi_version": definition.version,
        "value": None,
        "status": "missing",
        "computed_at": computed_at,
    }


def compute_kpi(
    session,
    definition,
    daily_input,
    store,
    computed_at,
    allow_historical=False,
):
    """
    Calculate one KPI using database models.

    allow_historical=True is used during restatement
    to calculate historical values using a specified version.
    """

    business_date = daily_input.business_date

    if not allow_historical and definition.effective_from > business_date:
        raise ValueError("KPI definition is not effective for this business date")

    if daily_input.store_id != store.store_id:
        raise StoreMismatchError("Store ID mismatch")

    flags = daily_input.completeness_flags or {}

    numerator = _get_source_value(
        definition.numerator_source,
        daily_input,
        store,
    )

    denominator = _get_source_value(
        definition.denominator_source,
        daily_input,
        store,
    )

    # Check whether required input data is missing.
    if (
        _is_missing(definition.numerator_source, numerator, flags)
        or _is_missing(definition.denominator_source, denominator, flags)
    ):
        return _missing_result(definition, daily_input, computed_at)

    # Avoid division by zero.
    if denominator == 0:
        return _missing_result(definition, daily_input, computed_at)

    # Calculate KPI value.
    value = float(numerator) / float(denominator)

    if definition.unit in ("percent", "percentage", "%"):
        value *= 100

    # Get the target for the store format and business month.
    target_month = date(business_date.year, business_date.month, 1)

    target = session.execute(
        select(TargetModel).where(
            TargetModel.format == store.format,
            TargetModel.month == target_month,
            TargetModel.kpi_id == definition.kpi_id,
        )
    ).scalars().first()

    if target is None:
        raise ValueError(
            f"Target not found for {store.format}, "
            f"{target_month}, {definition.kpi_id}"
        )

    # Determine KPI status using the target.
    status = _determine_status(
        value,
        target.target_value,
        definition.higher_is_better,
    )

    return {
        "store_id": daily_input.store_id,
        "business_date": business_date,
        "kpi_id": definition.kpi_id,
        "kpi_version": definition.version,
        "value": value,
        "status": status,
        "computed_at": computed_at,
    }
