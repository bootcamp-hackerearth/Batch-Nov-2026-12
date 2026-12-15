
from datetime import date, datetime


class Target:
    def __init__(self, format: str, month: date, kpi_id: str, target_value: float):

        if not isinstance(format, str) or not format.strip():
            raise ValueError("Format must be a non-empty string")

        if not isinstance(month, date) or isinstance(month, datetime):
            raise ValueError("Month must be a valid date")

        if not isinstance(kpi_id, str) or not kpi_id.strip():
            raise ValueError("KPI ID must be a non-empty string")

        if not isinstance(target_value, (int, float)) or isinstance(target_value, bool):
            raise ValueError("Target value must be numeric")

        self.format = format
        self.month = month
        self.kpi_id = kpi_id
        self.target_value = target_value

    def __repr__(self):
        return (
            f"Target(format={self.format!r}, "
            f"month={self.month!r}, "
            f"kpi_id={self.kpi_id!r}, "
            f"target_value={self.target_value!r})"
        )


if __name__ == "__main__":
    target = Target(("Supermarket", date(2026, 12, 1), "KPI001", 0.25))
    print(target)
