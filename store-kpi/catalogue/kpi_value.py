from datetime import date
import time

class KPIValue:

    def __init__(self, store_id: str, business_date: date, kpi_id: str, kpi_version: int,
                 value: float, status: str, computed_at: time):
        
        self.store_id = store_id
        self.business_date = business_date
        self.kpi_id = kpi_id
        self.kpi_version = kpi_version
        self.value = value
        self.status = status
        self.computed_at = computed_at

    def __repr__(self):
        return (
            f"KPIValue(store_id={self.store_id!r}, business_date={self.business_date!r}, "
            f"kpi_id={self.kpi_id!r}, kpi_version={self.kpi_version!r}, "
            f"value={self.value!r}, status={self.status!r}, "
            f"computed_at={self.computed_at!r})"
        )


if __name__ == "__main__":
    kpi_value = KPIValue("store_123", date.today(), "kpi_456", 1, 100.0, "on_track", time.time())
    print(kpi_value)