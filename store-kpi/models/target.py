
class TargetPerFormatAndMonth:

    def __init__(
        self,
        format: str,
        month: str,
        kpi_id: str,
        target_value: float
    ):
        self.format = format
        self.month = month
        self.kpi_id = kpi_id
        self.target_value = target_value
