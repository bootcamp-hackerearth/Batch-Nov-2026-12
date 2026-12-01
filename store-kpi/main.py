from datetime import date, datetime
from decimal import Decimal

from catalogue.definition import Catalogue
from models.kpi_value import ComputedValues
from models.store import StoreMaster
from models.store_input import RawDailyInput
from models.target import TargetPerDateFormat


business_date = date(2026, 11, 30)

catalogue = Catalogue(
    kpi_id="NET_SALES",
    version=1,
    name="Net sales",
    formula="sum(net_sales)",
    unit="INR",
    higher_is_better=True,
    owner="Retail Operations",
    effective_from=date(2026, 1, 1),
)
print(f"Catalogue: {catalogue}")

store = StoreMaster(
    store_id="STORE-001",
    format="Express",
    selling_area_sqft=2500,
    region="South",
    opened_on=date(2024, 6, 15),
)
print(f"StoreMaster: {store}")

raw_daily_input = RawDailyInput(
    store_id="STORE-001",
    business_date=business_date,
    net_sales=Decimal("125000.00"),
    transactions=420,
    footfall=650,
    labour_cost=Decimal("18000.00"),
    shrink_value=Decimal("750.00"),
    active_skus=1200,
    in_stock_skus=1140,
    completeness_flags={"sales": True, "inventory": True},
)
print(f"RawDailyInput: {raw_daily_input}")

computed_values = ComputedValues(
    store_id="STORE-001",
    business_date=business_date,
    kpi_id="NET_SALES",
    kpi_version=1,
    value=Decimal("125000.00"),
    status="complete",
    computed_at=datetime(2026, 12, 1, 9, 0),
)
print(f"ComputedValues: {computed_values}")

target = TargetPerDateFormat(
    format="Express",
    month=date(2026, 11, 1),
    kpi_id="NET_SALES",
    target_value=Decimal("120000.00"),
)
print(f"TargetPerDateFormat: {target}")
