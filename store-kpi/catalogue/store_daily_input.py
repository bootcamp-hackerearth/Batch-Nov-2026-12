
from datetime import date, datetime
from typing import Optional


class StoreDailyInput:

    def __init__(self, store_id: str, business_date: date, net_sales: Optional[float], transactions: Optional[int],
                 footfall: Optional[int], labour_cost: Optional[float], shrink_value: Optional[float], active_skus: Optional[int],
                 in_stock_skus: Optional[int], completeness_flags: dict):

        if not isinstance(store_id, str) or not store_id.strip():
            raise ValueError("Store ID must be a non-empty string")

        if not isinstance(business_date, date) or isinstance(business_date, datetime):
            raise ValueError("Business date must be a valid date")

        if net_sales is not None and not isinstance(net_sales, (int, float)):
            raise ValueError("Net sales must be numeric")

        if transactions is not None and (not isinstance(transactions, int) or isinstance(transactions, bool)):
            raise ValueError("Transactions must be an integer")

        if footfall is not None and (not isinstance(footfall, int) or isinstance(footfall, bool)):
            raise ValueError("Footfall must be an integer")

        if labour_cost is not None and not isinstance(labour_cost, (int, float)):
            raise ValueError("Labour cost must be numeric")

        if shrink_value is not None and not isinstance(shrink_value, (int, float)):
            raise ValueError("Shrink value must be numeric")

        if active_skus is not None and (not isinstance(active_skus, int) or isinstance(active_skus, bool)):
            raise ValueError("Active SKUs must be an integer")

        if in_stock_skus is not None and (not isinstance(in_stock_skus, int) or isinstance(in_stock_skus, bool)):
            raise ValueError("In-stock SKUs must be an integer")

        if not isinstance(completeness_flags, dict):
            raise ValueError("Completeness flags must be a dictionary")

        if not all(isinstance(value, bool) for value in completeness_flags.values()):
            raise ValueError("Completeness flag values must be boolean")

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
        completeness_flags={"net_sales": True, "footfall": True, "transactions": True, "footfall": True}
    )

    print(store_daily_input)