from datetime import date

class StoreDailyInput:

    def __init__(self, store_id: str, business_date: date, net_sales: float, transactions: int,
                 footfall: int, labour_cost: float, shrink_value: float, active_skus: int,
                 in_stock_skus: int, completeness_flag: dict):

        self.__store_id = store_id
        self.__business_date = business_date
        self.__net_sales = net_sales
        self.__transactions = transactions
        self.__footfall = footfall
        self.__labour_cost = labour_cost
        self.__shrink_value = shrink_value
        self.__active_skus = active_skus
        self.__in_stock_skus = in_stock_skus
        self.__completeness_flag = completeness_flag

    def get_store_id(self) -> str:
        return self.__store_id

    def get_business_date(self) -> date:
        return self.__business_date

    def get_net_sales(self) -> float:
        return self.__net_sales

    def get_transactions(self) -> int:
        return self.__transactions

    def get_footfall(self) -> int:
        return self.__footfall

    def get_labour_cost(self) -> float:
        return self.__labour_cost

    def get_shrink_value(self) -> float:
        return self.__shrink_value

    def get_active_skus(self) -> int:
        return self.__active_skus

    def get_in_stock_skus(self) -> int:
        return self.__in_stock_skus

    def get_completeness_flag(self) -> dict:
        return self.__completeness_flag

    def set_store_id(self, value: str):
        self.__store_id = value

    def set_business_date(self, value: date):
        self.__business_date = value

    def set_net_sales(self, value: float):
        self.__net_sales = value

    def set_transactions(self, value: int):
        self.__transactions = value

    def set_footfall(self, value: int):
        self.__footfall = value

    def set_labour_cost(self, value: float):
        self.__labour_cost = value

    def set_shrink_value(self, value: float):
        self.__shrink_value = value

    def set_active_skus(self, value: int):
        self.__active_skus = value

    def set_in_stock_skus(self, value: int):
        self.__in_stock_skus = value

    def set_completeness_flag(self, value: dict):
        self.__completeness_flag = value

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
        completeness_flag={"net_sales": True, "transactions": True}
    )

    print(f"Store ID: {store_daily_input.get_store_id()}")
    print(f"Business Date: {store_daily_input.get_business_date()}")
    print(f"Net Sales: {store_daily_input.get_net_sales()}")
    print(f"Transactions: {store_daily_input.get_transactions()}")
    print(f"Footfall: {store_daily_input.get_footfall()}")
    print(f"Labour Cost: {store_daily_input.get_labour_cost()}")
    print(f"Shrink Value: {store_daily_input.get_shrink_value()}")
    print(f"Active SKUs: {store_daily_input.get_active_skus()}")
    print(f"In Stock SKUs: {store_daily_input.get_in_stock_skus()}")
    print(f"Completeness Flag: {store_daily_input.get_completeness_flag()}")
    store_daily_input.set_net_sales(12000.0)
    print(f"Updated Net Sales: {store_daily_input.get_net_sales()}")