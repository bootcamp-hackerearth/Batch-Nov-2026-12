from datetime import date
class StoreMaster:

    def __init__(
        self,
        store_id: str,
        format: str,
        selling_area_sqft: int,
        region: str,
        opened_on: date
    ):
        self.store_id = store_id
        self.format = format
        self.selling_area_sqft = selling_area_sqft
        self.region = region
        self.opened_on = opened_on

