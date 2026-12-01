from datetime import date

class Store:
    def __init__(self, store_id: str, format: str, selling_area_sqft: float, 
                 region: str, opened_on: date):
        self.__store_id = store_id
        self.__format = format
        self.__selling_area_sqft = selling_area_sqft
        self.__region = region
        self.__opened_on = opened_on   

    def get_store_id(self) -> str:
        return self.__store_id

    def get_format(self) -> str:
        return self.__format

    def get_selling_area_sqft(self) -> float:
        return self.__selling_area_sqft

    def get_region(self) -> str:
        return self.__region

    def get_opened_on(self) -> date:
        return self.__opened_on

    def set_store_id(self, value: str):
        self.__store_id = value

    def set_format(self, value: str):
        self.__format = value

    def set_selling_area_sqft(self, value: float):
        self.__selling_area_sqft = value

    def set_region(self, value: str):
        self.__region = value

    def set_opened_on(self, value: date):
        self.__opened_on = value

if __name__ == "__main__":
    store = Store("S001", "Supermarket", 1500.0, "North", date(2020, 5, 15))
    print(f"Store ID: {store.get_store_id()}")
    print(f"Format: {store.get_format()}")
    print(f"Selling Area (sqft): {store.get_selling_area_sqft()}")
    print(f"Region: {store.get_region()}")
    print(f"Opened On: {store.get_opened_on()}")
    store.set_opened_on(date(2021, 1, 1))
    print(f"Opened On after change: {store.get_opened_on()}")