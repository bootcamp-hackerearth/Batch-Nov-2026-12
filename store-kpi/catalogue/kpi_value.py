from datetime import date
import time


from datetime import date, time, datetime
import math


class KPIValue:

    VALID_STATUSES = {"on_track", "watch", "off_track", "no_data"}

    def __init__(self, store_id: str, business_date: date, kpi_id: str, kpi_version: int, value: float | None,
                 status: str, computed_at: datetime):

        if not isinstance(store_id, str) or not store_id.strip():
            raise ValueError("Store ID must be a non-empty string")

        if not isinstance(business_date, date) or isinstance(business_date, datetime):
            raise ValueError("Business date must be a valid date")

        if not isinstance(kpi_id, str) or not kpi_id.strip():
            raise ValueError("KPI ID must be a non-empty string")

        if not isinstance(kpi_version, int) or isinstance(kpi_version, bool) or kpi_version <= 0:
            raise ValueError("KPI version must be a positive integer")

        if value is None:
            if status != "no_data":
                raise ValueError("KPI value cannot be None")

        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("KPI value must be numeric")

            if not math.isfinite(value):
                raise ValueError("KPI value must be finite")

        if not isinstance(status, str) or status not in self.VALID_STATUSES:
            raise ValueError(f"Status must be one of {self.VALID_STATUSES}")

        if not isinstance(computed_at, datetime):
            raise ValueError("Computed_at must be a valid date time")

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
    kpi_value = KPIValue(
        "store_123",
        date.today(),
        "kpi_456",
        1,
        100.0,
        "on_track",
        datetime.now().time()
    )

    print(kpi_value)