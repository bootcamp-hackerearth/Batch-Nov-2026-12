from datetime import date
import time

class KPIValue:

    def __init__(self, store_id: str, business_date: date, kpi_id: str, kpi_version: int,
                 value: float, status: str, computed_at: time):
        self.__store_id = store_id
        self.__business_date = business_date
        self.__kpi_id = kpi_id
        self.__kpi_version = kpi_version
        self.__value = value
        self.__status = status
        self.__computed_at = computed_at

    def get_store_id(self) -> str:
        return self.__store_id

    def get_business_date(self) -> date:
        return self.__business_date

    def get_kpi_id(self) -> str:
        return self.__kpi_id

    def get_kpi_version(self) -> int:
        return self.__kpi_version

    def get_value(self) -> float:
        return self.__value

    def get_status(self) -> str:
        return self.__status

    def get_computed_at(self) -> time:
        return self.__computed_at

    def set_store_id(self, store_id: str):
        self.__store_id = store_id

    def set_business_date(self, business_date: date):
        self.__business_date = business_date

    def set_kpi_id(self, kpi_id: str):
        self.__kpi_id = kpi_id

    def set_kpi_version(self, kpi_version: int):
        self.__kpi_version = kpi_version

    def set_value(self, value: float):
        self.__value = value

    def set_status(self, status: str):
        self.__status = status

    def set_computed_at(self, computed_at: time):
        self.__computed_at = computed_at

if __name__ == "__main__":
    kpi_value = KPIValue("store_123", date.today(), "kpi_456", 1, 100.0, "on_track", time.time())
    print(kpi_value.get_store_id())
    print(kpi_value.get_business_date())
    print(kpi_value.get_kpi_id())
    print(kpi_value.get_kpi_version())
    print(kpi_value.get_value())
    print(kpi_value.get_status())
    print(kpi_value.get_computed_at())
    kpi_value.set_value(200.0)
    print(f"Updated value: {kpi_value.get_value()}")