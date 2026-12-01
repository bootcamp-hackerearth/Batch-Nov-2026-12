from datetime import date


class StoreMaster:

    def __init__(
        self,
        store_id: str,
        format: str,
        selling_area_sqft: int,
        region: str,
        opened_on: date
    ):
        self.store_id = store_id
        self.format = format
        self.selling_area_sqft = selling_area_sqft
        self.region = region
        self.opened_on = opened_on

from datetime import date



class rawDailyInputs:

    def __init__(
        self,
        store_id: str,
        business_date: date,
        net_sales: float,
        transactions: int,
        footfall: int,
        labour_cost: float,
        shrink_value: float,
        active_skus: int,
        in_stock_skus: int,
        completeness_flags: dict
    ):
        self.store_id = store_id
        self.business_date = business_date
        self.net_sales = net_sales
        self.transactions = transactions
        self.footfall = footfall
        self.labour_cost = labour_cost
        self.shrink_value = shrink_value
        self.active_skus = active_skus
        self.in_stock_skus = in_stock_skus
        self.completeness_flags = completeness_flags