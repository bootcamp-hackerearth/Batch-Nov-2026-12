from datetime import date
from dataclasses import dataclass

@dataclass
class Target:
    format: str
    month: date
    kpi_id: str
    target_value: float


if __name__ == "__main__":
    target = Target("monthly", date(2024, 6, 1), "sales", 10000.0)
    print(target)
    