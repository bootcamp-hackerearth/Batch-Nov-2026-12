from datetime import date
class Target:

    def __init__(self, format: str, month: date, kpi_id: str, target_value: float):
        self.format = format
        self.month = month
        self.kpi_id = kpi_id
        self.target_value = target_value

    def get_format(self) -> str:
        return self.format
    def get_month(self) -> date:
        return self.month
    def get_kpi_id(self) -> str:
        return self.kpi_id
    def get_target_value(self) -> float:
        return self.target_value
    def set_format(self, format: str):
        self.format = format
    def set_month(self, month: date):
        self.month = month
    def set_kpi_id(self, kpi_id: str):
        self.kpi_id = kpi_id
    def set_target_value(self, target_value: float):
        self.target_value = target_value

if __name__ == "__main__":
    target = Target("monthly", date(2024, 6, 1), "sales", 10000.0)
    print(target.get_format())
    print(target.get_month())
    print(target.get_kpi_id())
    print(target.get_target_value())