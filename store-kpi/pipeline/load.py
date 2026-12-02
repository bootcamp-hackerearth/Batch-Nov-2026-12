from datetime import date, timedelta


def get_previous_business_date(current_date=None):
    if current_date is None:
        current_date = date.today()
    return current_date - timedelta(days=1)


class DailyPipeline:
    def __init__(
        self,
        pos_loader,
        footfall_loader,
        labour_loader,
        stock_loader
    ):
        self.pos_loader = pos_loader
        self.footfall_loader = footfall_loader
        self.labour_loader = labour_loader
        self.stock_loader = stock_loader

    def load_data(self, business_date=None):
        if business_date is None:
            business_date = get_previous_business_date()

        pos_data = self.pos_loader(business_date)
        footfall_data = self.footfall_loader(business_date)
        labour_data = self.labour_loader(business_date)
        stock_data = self.stock_loader(business_date)

        return {
            "business_date": business_date,
            "pos": pos_data,
            "footfall": footfall_data,
            "labour": labour_data,
            "stock": stock_data
        }

    def check_completeness(self, loaded_data):
        return {
            "pos": loaded_data["pos"] is not None,
            "footfall": loaded_data["footfall"] is not None,
            "labour": loaded_data["labour"] is not None,
            "stock": loaded_data["stock"] is not None
        }

    def get_run_status(self, completeness):
        if all(completeness.values()):
            return "complete"
        return "complete_with_gaps"