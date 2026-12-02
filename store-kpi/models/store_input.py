
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class StoreDailyInput:
    store_id: str
    business_date: date
    net_sales: Decimal | None
    transactions: int | None
    footfall: int | None
    labour_cost: Decimal | None
    shrink_value: Decimal | None
    active_skus: int | None
    in_stock_skus: int | None
    completeness_flag: dict


if __name__ == "__main__":

    store_daily_input = StoreDailyInput(
        store_id="S001",
        business_date=date(2026, 12, 2),
        net_sales=Decimal("10000.00"),
        transactions=150,
        footfall=200,
        labour_cost=Decimal("3000.00"),
        shrink_value=Decimal("500.00"),
        active_skus=1200,
        in_stock_skus=1100,
        completeness_flag={
    "net_sales": True,
    "transactions": False,
    "footfall": True,
    "labour_cost": True,
    "shrink_value": True,
    "active_skus": True,
    "in_stock_skus": True}
                     
    )

    print(store_daily_input)

    store_daily_input.net_sales = Decimal("12000.00")

    print("Updated Net Sales:", store_daily_input.net_sales)