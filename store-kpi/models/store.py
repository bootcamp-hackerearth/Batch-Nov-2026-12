from dataclasses import dataclass
from datetime import date


@dataclass
class StoreMaster:
    store_id: str
    format: str
    selling_area_sqft: int
    region: str
    opened_on: date
if __name__ == "__main__":

    store = StoreMaster(
        store_id="S001",
        format="Supermarket",
        selling_area_sqft=2500,
        region="Kerala",
        opened_on=date(2023, 9, 15)
    )

    print("Store Master Details:")
    print("Store ID:", store.store_id)
    print("Format:", store.format)
    print("Selling Area:", store.selling_area_sqft, "sqft")
    print("Region:", store.region)
    print("Opened On:", store.opened_on)