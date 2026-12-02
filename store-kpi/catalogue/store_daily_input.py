from datetime import date
from typing import Optional

class StoreDailyInput:
    '''
    Represents the daily input data for a store on a specific business date.
    Data may be missing (None) if the feed did not arrive or was incomplete. 

    '''

    def __init__(self, store_id: str, business_date: date, net_sales: Optional[float], transactions: Optional[int],
                 footfall: Optional[int], labour_cost: Optional[float], shrink_value: Optional[float], active_skus: Optional[int],
                 in_stock_skus: Optional[int], completeness_flags: dict):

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


if __name__ == "__main__":
    store_daily_input = StoreDailyInput(
        store_id="S001",
        business_date=date(2023, 9, 15),
        net_sales=10000.0,
        transactions=150,
        footfall=200,
        labour_cost=3000.0,
        shrink_value=500.0,
        active_skus=1200,
        in_stock_skus=1100,
        completeness_flags={"pos": True, "footfall": True, "labour": True, "stock": True}
    )

    print(f"Store ID: {store_daily_input.store_id}")
    print(f"Business Date: {store_daily_input.business_date}")
    print(f"Net Sales: {store_daily_input.net_sales}")
    print(f"Transactions: {store_daily_input.transactions}")
    print(f"Footfall: {store_daily_input.footfall}")
    print(f"Labour Cost: {store_daily_input.labour_cost}")
    print(f"Shrink Value: {store_daily_input.shrink_value}")
    print(f"Active SKUs: {store_daily_input.active_skus}")
    print(f"In Stock SKUs: {store_daily_input.in_stock_skus}")
    print(f"Completeness Flag: {store_daily_input.completeness_flags}")
    store_daily_input.net_sales = 12000.0
    print(f"Updated Net Sales: {store_daily_input.net_sales}")