
from datetime import datetime
from math import inf

from catalogue.kpi_definition import KPIDefinition
from catalogue.kpi_value import KPIValue
from catalogue.store import Store
from catalogue.store_daily_input import StoreDailyInput
from catalogue.target import Target


# Formula expression: (numerator, denominator, multiplier)
KPI_FORMULAS = {
    "transactions/footfall": ("transactions", "footfall", 1),
    "net_sales/transactions": ("net_sales", "transactions", 1),
    "100*labour_cost/net_sales": ("labour_cost", "net_sales", 100),
    "100*shrink_value/net_sales": ("shrink_value", "net_sales", 100),
    "in_stock_skus/active_skus": ("in_stock_skus", "active_skus", 1),
    "net_sales/selling_area_sqft": ("net_sales", "selling_area_sqft", 1)
}


# Maps individual input fields to their source feeds. Used to check completeness flags.
# Source is the name of the data field (e.g., "net_sales").
SOURCE_GROUPS = {
    "net_sales": "pos",
    "transactions": "pos",
    "footfall": "footfall",
    "labour_cost": "labour",
    "shrink_value": "stock",
    "active_skus": "stock",
    "in_stock_skus": "stock"
}


def _normalize_formula(formula: str) -> str:
    """Extract the mathematical expression from the formula text."""
    expression = formula.split("=", maxsplit=1)[-1]
    return expression.replace(" ", "").lower()


def _get_source_value(source: str, daily_input: StoreDailyInput, store: Store):
    """Retrieve a source value from the appropriate object."""

    if source == "selling_area_sqft":   # For kpi formula "net_sales/selling_area_sqft"
        return store.selling_area_sqft

    if not hasattr(daily_input, source):
        raise ValueError(f"Unsupported KPI source: {source}")

    return getattr(daily_input, source)


def _is_input_missing(source, value, completeness_flags):
    """
    Check whether an input is missing or incomplete.

    Function returns True if the input is missing or incomplete, and False otherwise.

    Completeness flag is True if the feed is complete, False if incomplete, and missing if the 
    feed is not present in the completeness_flags dictionary.

    completeness_flags = {
    "pos": True,
    "footfall": True,
    "labour": False,
    "stock": True
    }

    """

    # Check whether the actual value is missing
    if value is None:
        return True

    # Find which feed provides this source
    feed = SOURCE_GROUPS.get(source)

    # Unknown source: treat as missing
    if feed is None:
        return True

    # Missing completeness flag: treat as incomplete
    if feed not in completeness_flags:
        return True

    # False means the feed is incomplete
    if completeness_flags[feed] is False:
        return True

    return False


def _determine_status(value: float, target_value: float, higher_is_better: bool) -> str:

    if target_value <= 0:
        raise ValueError("Target value must be greater than zero")

    if higher_is_better:
        achievement = (value / target_value) * 100
    else:
        achievement = (
            inf if value == 0   # Division by zero gives infinite achievement if lower is better
            else (target_value / value) * 100
        )

    if achievement >= 98:
        return "on_track"

    if achievement >= 90:
        return "watch"

    return "off_track"


def compute_kpi(
    definition: KPIDefinition,
    daily_input: StoreDailyInput,
    store: Store,
    target: Target,
    computed_at: datetime
) -> KPIValue:
    """
    Compute a KPI for a store and business date.
    Returns a KPIValue object.
    """

    # Validate effective date.
    business_date = daily_input.business_date

    if definition.effective_from > business_date:
        raise ValueError(
            "KPI definition is not effective for this business date"
        )

    # Validate store association.
    if daily_input.store_id != store.store_id:
        raise ValueError("Store ID mismatch")

    # Identify the formula.
    formula = _normalize_formula(definition.formula)

    if formula not in KPI_FORMULAS:
        raise ValueError(f"Unsupported KPI formula: {formula}")

    numerator_source, denominator_source, multiplier = (KPI_FORMULAS[formula])

    # Retrieve required input values.
    numerator = _get_source_value(numerator_source, daily_input, store)

    denominator = _get_source_value(denominator_source, daily_input, store)

    # Check completeness.
    completeness_flags = daily_input.completeness_flag or {}

    required_sources = {numerator_source,denominator_source}

    # Check if any required source is missing or incomplete.
    missing = False

    for source in required_sources:
        value = _get_source_value(source, daily_input, store)

        if _is_input_missing(source, value, completeness_flags):
            missing = True
            break

    # Return missing KPI when required data is unavailable.
    if missing:
        return KPIValue(
            store_id=daily_input.store_id,
            business_date=business_date,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            value=None,
            status="missing",
            computed_at=computed_at.time()
        )

    # Prevent division by zero.
    if denominator == 0:
        raise ZeroDivisionError(
            f"Cannot calculate {definition.name}: denominator is zero"
        )

    # Calculate KPI.
    value = (numerator / denominator) * multiplier

    # Validate target.
    if target.kpi_id != definition.kpi_id:
        raise ValueError("Target KPI ID does not match definition")

    if target.format != store.format:
        raise ValueError("Target format does not match store format")

    if (
        target.month.year != business_date.year
        or target.month.month != business_date.month
    ):
        raise ValueError("Target does not match business date month")

    # Determine status using R-02.
    status = _determine_status(
        value,
        target.target_value,
        definition.higher_is_better
    )

    # Return the computed KPIValue.
    return KPIValue(
        store_id=daily_input.store_id,
        business_date=business_date,
        kpi_id=definition.kpi_id,
        kpi_version=definition.version,
        value=value,
        status=status,
        computed_at=computed_at.time()
    )

if __name__ == "__main__":
    from datetime import date, datetime

    from catalogue.kpi_definition import KPIDefinition
    from catalogue.store_daily_input import StoreDailyInput
    from catalogue.store import Store
    from catalogue.target import Target

    # Create KPI definition
    definition = KPIDefinition(
        kpi_id="conversion_rate",
        version=1,
        name="Conversion Rate",
        formula="transactions / footfall",
        unit="ratio",
        higher_is_better=True,
        owner="Store Operations",
        effective_from=date(2026, 1, 1)
    )

    # Create daily input
    daily_input = StoreDailyInput(
        store_id="S001",
        business_date=date(2026, 12, 1),
        net_sales=50000,
        transactions=100,
        footfall=500,
        labour_cost=8000,
        shrink_value=500,
        active_skus=1000,
        in_stock_skus=950,
        completeness_flag={
            "pos": True,
            "footfall": True,
            "labour": True,
            "stock": True
        }
    )

    # Create store
    store = Store(
        store_id="S001",
        format="Supermarket",
        selling_area_sqft=5000,
        region="South",
        opened_on=date(2025, 1, 1)
    )

    # Create target
    target = Target(
        format="Supermarket",
        month=date(2026, 12, 1),
        kpi_id="conversion_rate",
        target_value=0.20
    )

    # Compute KPI
    result = compute_kpi(
        definition=definition,
        daily_input=daily_input,
        store=store,
        target=target,
        computed_at=datetime.now()
    )

    # Display result
    print("KPI ID:", result.kpi_id)
    print("Store ID:", result.store_id)
    print("Business Date:", result.business_date)
    print("Value:", result.value)
    print("Status:", result.status)
    print("Computed At:", result.computed_at)
