class KPIValue:
    def __init__(
        self,
        store_id,
        business_date,
        kpi_id,
        kpi_version,
        value,
        status,
        computed_at
    ):
        self.store_id = store_id
        self.business_date = business_date
        self.kpi_id = kpi_id
        self.kpi_version = kpi_version
        self.value = value
        self.status = status
        self.computed_at = computed_at