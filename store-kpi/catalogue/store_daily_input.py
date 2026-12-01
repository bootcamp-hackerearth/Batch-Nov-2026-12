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

    @property
    def store_id(self) -> str:
        return self.__store_id

    @property
    def business_date(self) -> date:
        return self.__business_date

    @property
    def net_sales(self) -> float:
        return self.__net_sales

    @property
    def transactions(self) -> int:
        return self.__transactions

    @property
    def footfall(self) -> int:
        return self.__footfall

    @property
    def labour_cost(self) -> float:
        return self.__labour_cost

    @property
    def shrink_value(self) -> float:
        return self.__shrink_value

    @property
    def active_skus(self) -> int:
        return self.__active_skus

    @property
    def in_stock_skus(self) -> int:
        return self.__in_stock_skus

    @property
    def completeness_flag(self) -> dict:
        return self.__completeness_flag

    @store_id.setter
    def store_id(self, value: str):
        self.__store_id = value

    @business_date.setter
    def business_date(self, value: date):
        self.__business_date = value

    @net_sales.setter
    def net_sales(self, value: float):
        self.__net_sales = value

    @transactions.setter
    def transactions(self, value: int):
        self.__transactions = value

    @footfall.setter
    def footfall(self, value: int):
        self.__footfall = value

    @labour_cost.setter
    def labour_cost(self, value: float):
        self.__labour_cost = value

    @shrink_value.setter
    def shrink_value(self, value: float):
        self.__shrink_value = value

    @active_skus.setter
    def active_skus(self, value: int):
        self.__active_skus = value

    @in_stock_skus.setter
    def in_stock_skus(self, value: int):
        self.__in_stock_skus = value

    @completeness_flag.setter
    def completeness_flag(self, value: dict):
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

    print(f"Store ID: {store_daily_input.store_id}")
    print(f"Business Date: {store_daily_input.business_date}")
    print(f"Net Sales: {store_daily_input.net_sales}")
    print(f"Transactions: {store_daily_input.transactions}")
    print(f"Footfall: {store_daily_input.footfall}")
    print(f"Labour Cost: {store_daily_input.labour_cost}")
    print(f"Shrink Value: {store_daily_input.shrink_value}")
    print(f"Active SKUs: {store_daily_input.active_skus}")
    print(f"In Stock SKUs: {store_daily_input.in_stock_skus}")
    print(f"Completeness Flag: {store_daily_input.completeness_flag}")
    store_daily_input.net_sales = 12000.0
    print(f"Updated Net Sales: {store_daily_input.net_sales}")