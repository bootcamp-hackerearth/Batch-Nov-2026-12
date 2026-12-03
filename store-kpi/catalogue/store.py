from datetime import date

class Store:
    def __init__(self, store_id: str, format: str, selling_area_sqft: float, 
                 region: str, opened_on: date):

        if selling_area_sqft <= 0:
            raise ValueError("Selling area cannot be 0 or negative")
        
        self.store_id = store_id
        self.format = format
        self.selling_area_sqft = selling_area_sqft
        self.region = region
        self.opened_on = opened_on 

    def __repr__(self):
        return (
            f"Store(store_id={self.store_id!r}, "
            f"format={self.format!r}, "
            f"selling_area_sqft={self.selling_area_sqft!r}, "
            f"region={self.region!r}, "
            f"opened_on={self.opened_on!r})"
        )


if __name__ == "__main__":
    store = Store("S001", "Supermarket", 1500, "North", date(2020, 5, 15))
    print(store)