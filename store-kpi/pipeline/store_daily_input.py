class StoreDailyInput:
    def __init__(
        self,
        store_id,
        business_date,
        net_sales,
        transactions,
        footfall,
        labour_cost,
        shrink_value,
        active_skus,
        in_stock_skus,
        completeness_flags
    ):
        self.store_id = store_id
        self.business_date = business_date
        self.net_sales = net_sales
        self.transactions = transactions
        self.footfall = footfall
        self.labour_cost = labour_cost
        self.shrink_value = shrink_value
        self.active_skus = active_skus
        self.in_stock_skus = in_stock_skus
        self.completeness_flags = completeness_flags