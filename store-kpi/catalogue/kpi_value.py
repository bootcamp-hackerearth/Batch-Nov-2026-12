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


if __name__ == "__main__":
    kpi_value = KPIValue("store_123", date.today(), "kpi_456", 1, 100.0, "on_track", time.time())
    print(kpi_value.store_id)
    print(kpi_value.business_date)
    print(kpi_value.kpi_id)
    print(kpi_value.kpi_version)
    print(kpi_value.value)
    print(kpi_value.status)
    print(kpi_value.computed_at)
    kpi_value.value = 200.0
    print(f"Updated value: {kpi_value.value}")