from datetime import date

class Store:
    def __init__(self, store_id: str, format: str, selling_area_sqft: float, 
                 region: str, opened_on: date):
        self.__store_id = store_id
        self.__format = format
        self.__selling_area_sqft = selling_area_sqft
        self.__region = region
        self.__opened_on = opened_on   

    @property
    def store_id(self) -> str:
        return self.__store_id

    @property
    def format(self) -> str:
        return self.__format

    @property
    def selling_area_sqft(self) -> float:
        return self.__selling_area_sqft

    @property
    def region(self) -> str:
        return self.__region

    @property
    def opened_on(self) -> date:
        return self.__opened_on

    @store_id.setter
    def store_id(self, value: str):
        self.__store_id = value 

    @format.setter
    def format(self, value: str):
        self.__format = value

    @selling_area_sqft.setter
    def selling_area_sqft(self, value: float):
        self.__selling_area_sqft = value

    @region.setter
    def region(self, value: str):
        self.__region = value

    @opened_on.setter
    def opened_on(self, value: date):
        self.__opened_on = value

if __name__ == "__main__":
    store = Store("S001", "Supermarket", 1500.0, "North", date(2020, 5, 15))
    print(f"Store ID: {store.store_id}")
    print(f"Format: {store.format}")
    print(f"Selling Area (sqft): {store.selling_area_sqft}")
    print(f"Region: {store.region}")
    print(f"Opened On: {store.opened_on}")
    store.opened_on = date(2021, 1, 1)
    print(f"Opened On after change: {store.opened_on}")