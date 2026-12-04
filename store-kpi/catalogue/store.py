
from datetime import date, datetime


class Store:
    def __init__(self, store_id: str, format: str, selling_area_sqft: float, 
                 region: str, opened_on: date):

        if not isinstance(store_id, str) or not store_id.strip():
            raise ValueError("Store ID must be a non-empty string")

        if not isinstance(format, str) or not format.strip():
            raise ValueError("Store format must be a non-empty string")

        if not isinstance(selling_area_sqft, (int, float)) or isinstance(selling_area_sqft, bool):
            raise ValueError("Selling area must be numeric")

        if selling_area_sqft <= 0:
            raise ValueError("Selling area must be positive")

        if not isinstance(region, str) or not region.strip():
            raise ValueError("Region must be a non-empty string")

        if not isinstance(opened_on, date) or isinstance(opened_on, datetime):
            raise ValueError("Opened on must be a valid date")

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