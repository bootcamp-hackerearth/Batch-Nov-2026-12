from dataclasses import dataclass
from datetime import date


@dataclass
class StoreMaster:
    store_id: str
    format: str
    selling_area_sqft: int
    region: str
    opened_on: date
