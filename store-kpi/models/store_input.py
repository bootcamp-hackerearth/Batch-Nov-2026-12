
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class RawDailyInput:
    store_id: str
    business_date: date
    net_sales: Decimal
    transactions: int
    footfall: int
    labour_cost: Decimal
    shrink_value: Decimal
    active_skus: int
    in_stock_skus: int
    completeness_flags: dict
