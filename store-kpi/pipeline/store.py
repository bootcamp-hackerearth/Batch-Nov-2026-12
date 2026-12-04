class Store:

    def __init__(self, store_id, format, selling_area_sqft, region, opened_on, selling_area_history=None):

        self.store_id = store_id
        self.format = format
        self.selling_area_sqft = selling_area_sqft
        self.region = region
        self.opened_on = opened_on

        if selling_area_history is None:
            self.selling_area_history = [
                (opened_on, selling_area_sqft)
            ]
        else:
            self.selling_area_history = selling_area_history

    def get_selling_area(self, business_date):
        applicable_areas = [
            (effective_date, area)
            for effective_date, area in self.selling_area_history
            if effective_date <= business_date
        ]

        if not applicable_areas:
            return None

        return max(applicable_areas, key=lambda item: item[0])[1]