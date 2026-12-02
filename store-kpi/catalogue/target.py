from datetime import date
class Target:

    def __init__(self, format: str, month: date, kpi_id: str, target_value: float):
        self.format = format
        self.month = month
        self.kpi_id = kpi_id
        self.target_value = target_value


if __name__ == "__main__":
    target = Target("monthly", date(2024, 6, 1), "sales", 10000.0)
    print(target.format)
    print(target.month)
    print(target.kpi_id)
    print(target.target_value)