class KPIStore:
    def __init__(self):
        self.records = []

    def add_records(self, new_records):
        self.records.extend(new_records)

    def get_records(self, store_id=None, business_date=None, kpi_id=None):
        results = self.records

        if store_id is not None:
            results = [
                record for record in results
                if record.store_id == store_id
            ]

        if business_date is not None:
            results = [
                record for record in results
                if record.business_date == business_date
            ]

        if kpi_id is not None:
            results = [
                record for record in results
                if record.kpi_id == kpi_id
            ]

        return results