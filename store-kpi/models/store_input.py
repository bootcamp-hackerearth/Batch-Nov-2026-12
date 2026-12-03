from datetime import date

from pipeline.completeness import set_completeness_flag


class StoreDailyInput:

    def __init__(
        self,
        store_id: str,
        business_date: date,
        net_sales: float | None,
        transactions: int | None,
        footfall: int | None,
        labour_cost: float | None,
        shrink_value: float | None,
        active_skus: int | None,
        in_stock_skus: int | None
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

        raw_data = {
            "net_sales": self.net_sales,
            "transactions": self.transactions,
            "footfall": self.footfall,
            "labour_cost": self.labour_cost,
            "shrink_value": self.shrink_value,
            "active_skus": self.active_skus,
            "in_stock_skus": self.in_stock_skus
        }

        self.completeness_flag = set_completeness_flag(raw_data)


if __name__ == "__main__":

    store_daily_input = StoreDailyInput(
        store_id="S001",
        business_date=date(2026, 12, 2),
        net_sales=10000.00,
        transactions=None,
        footfall=200,
        labour_cost=3000.00,
        shrink_value=500.00,
        active_skus=1200,
        in_stock_skus=1100
    )
    
