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

    def __repr__(self):
        return (
            f"StoreDailyInput(store_id={self.store_id!r}, business_date={self.business_date!r}, "
            f"net_sales={self.net_sales!r}, transactions={self.transactions!r}, "
            f"footfall={self.footfall!r}, labour_cost={self.labour_cost!r}, "
            f"shrink_value={self.shrink_value!r}, active_skus={self.active_skus!r}, "
            f"in_stock_skus={self.in_stock_skus!r}, "
            f"completeness_flags={self.completeness_flags!r})"
        )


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

    print(store_daily_input)