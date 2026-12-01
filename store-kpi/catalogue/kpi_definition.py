from datetime import date

class KPIDefinition:

    def __init__(self, kpi_id: str, version: int, name: str, formula: str, unit: str,
                 higher_is_better: bool, owner: str, effective_from: date):
        self.__kpi_id = kpi_id
        self.__version = version
        self.__name = name
        self.__formula = formula
        self.__unit = unit
        self.__higher_is_better = higher_is_better
        self.__owner = owner
        self.__effective_from = effective_from

    def get_kpi_id(self) -> str:
        return self.__kpi_id

    def get_version(self) -> int:
        return self.__version

    def get_name(self) -> str:
        return self.__name

    def get_formula(self) -> str:
        return self.__formula

    def get_unit(self) -> str:
        return self.__unit

    def get_higher_is_better(self) -> bool:
        return self.__higher_is_better

    def get_owner(self) -> str:
        return self.__owner

    def get_effective_from(self) -> date:
        return self.__effective_from

    def set_kpi_id(self, value: str):
        self.__kpi_id = value

    def set_version(self, value: int):
        self.__version = value

    def set_name(self, value: str):
        self.__name = value

    def set_formula(self, value: str):
        self.__formula = value

    def set_unit(self, value: str):
        self.__unit = value

    def set_higher_is_better(self, value: bool):
        self.__higher_is_better = value

    def set_owner(self, value: str):
        self.__owner = value

    def set_effective_from(self, value: date):
        self.__effective_from = value

if __name__ == "__main__":
    kpi = KPIDefinition(
        kpi_id="KPI001",
        version=1,
        name="Customer Satisfaction",
        formula="(Number of Satisfied Customers / Total Customers) * 100",
        unit="Percentage",
        higher_is_better=True,
        owner="John Doe",
        effective_from=date(2023, 1, 1)
    )

    print(f"KPI ID: {kpi.get_kpi_id()}")
    print(f"Version: {kpi.get_version()}")
    print(f"Name: {kpi.get_name()}")
    print(f"Formula: {kpi.get_formula()}")
    print(f"Unit: {kpi.get_unit()}")
    print(f"Higher is Better: {kpi.get_higher_is_better()}")
    print(f"Owner: {kpi.get_owner()}")
    print(f"Effective From: {kpi.get_effective_from()}")
    kpi.set_version(2)
    print(f"Updated Version: {kpi.get_version()}")
