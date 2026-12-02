from datetime import date

class Store:
    def __init__(self, store_id: str, format: str, selling_area_sqft: float, 
                 region: str, opened_on: date):
        self.store_id = store_id
        self.format = format
        self.selling_area_sqft = selling_area_sqft
        self.region = region
        self.opened_on = opened_on   


if __name__ == "__main__":
    store = Store("S001", "Supermarket", 1500.0, "North", date(2020, 5, 15))
    print(f"Store ID: {store.store_id}")
    print(f"Format: {store.format}")
    print(f"Selling Area (sqft): {store.selling_area_sqft}")
    print(f"Region: {store.region}")
    print(f"Opened On: {store.opened_on}")
    store.opened_on = date(2021, 1, 1)
    print(f"Opened On after change: {store.opened_on}")