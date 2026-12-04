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

    def __str__(self):
        return f"Store {self.store_id} ({self.format})"

    def __repr__(self):
        return(
            f"StoreMaster(store_id='{self.store_id}', "
            f"format='{self.format}', "
            f"selling_area_sqft={self.selling_area_sqft}, "
            f"region='{self.region}', "
            f"opened_on={self.opened_on})"
        )
        
    def __str__(self):
        return f"Store {self.store_id} ({self.format})"

    
    def __eq__(self, other):
        if not isinstance(other, StoreMaster):
            return NotImplemented
        return self.store_id == other.store_id

    def __lt__(self, other):
        return self.selling_area_sqft < other.selling_area_sqft

    def __gt__(self, other):
        return self.selling_area_sqft > other.selling_area_sqft
    def __eq__(self, other):
        if not isinstance(other, StoreMaster):
            return NotImplemented

        return self.store_id == other.store_id
if __name__=="__main__":
 store1=StoreMaster("S001","Medium",2500,"kerala",date(2026,12,1))
 store2=StoreMaster("S001","Medium",5000,"kerala",date(2026,12,4))

 print(store1)
 print(repr(store2))
 print(store1==store2)
 print(store1>store2)
 print(store1<store2)
   


