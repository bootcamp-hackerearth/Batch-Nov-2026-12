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

    @property
    def kpi_id(self) -> str:
        return self.__kpi_id

    @property
    def version(self) -> int:
        return self.__version

    @property
    def name(self) -> str:
        return self.__name

    @property
    def formula(self) -> str:
        return self.__formula

    @property
    def unit(self) -> str:
        return self.__unit

    @property
    def higher_is_better(self) -> bool:
        return self.__higher_is_better

    @property
    def owner(self) -> str:
        return self.__owner

    @property
    def effective_from(self) -> date:
        return self.__effective_from

    @kpi_id.setter
    def kpi_id(self, value: str):
        self.__kpi_id = value

    @version.setter
    def version(self, value: int):
        self.__version = value

    @name.setter
    def name(self, value: str):
        self.__name = value

    @formula.setter
    def formula(self, value: str):
        self.__formula = value

    @unit.setter
    def unit(self, value: str):
        self.__unit = value

    @higher_is_better.setter
    def higher_is_better(self, value: bool):
        self.__higher_is_better = value

    @owner.setter
    def owner(self, value: str):
        self.__owner = value

    @effective_from.setter
    def effective_from(self, value: date):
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

    print(f"KPI ID: {kpi.kpi_id}")
    print(f"Version: {kpi.version}")
    print(f"Name: {kpi.name}")
    print(f"Formula: {kpi.formula}")
    print(f"Unit: {kpi.unit}")
    print(f"Higher is Better: {kpi.higher_is_better}")
    print(f"Owner: {kpi.owner}")
    print(f"Effective From: {kpi.effective_from}")
    kpi.version = 2
    print(f"Updated Version: {kpi.version}")
