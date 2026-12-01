from datetime import date, datetime


class ComputedValues:

    def __init__(
        self,
        store_id: str,
        business_date: date,
        kpi_id: str,
        kpi_version: int,
        value: float,
        status: str,
        computed_at: datetime
    ):
        self.store_id = store_id
        self.business_date = business_date
        self.kpi_id = kpi_id
        self.kpi_version = kpi_version
        self.value = value
        self.status = status
        self.computed_at = computed_at
