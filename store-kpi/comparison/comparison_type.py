from abc import ABC,abstractmethod
from statistics import median
from models.decorator import log_execution_time


class BaseComparison(ABC):
    def __init__(self, kpi_id):
        self.kpi_id = kpi_id
    @abstractmethod
    def compare(self, values):
        pass


class FairComparison(BaseComparison):
    def __init__(self, kpi_id):
        super().__init__(kpi_id)
    @log_execution_time
    def compare(self, values):
        format_median = median(values.values())


        results = {}

        for store_id, value in values.items():
            results[store_id] = (value / format_median) * 100

        return {
            "available": True,
            "median": format_median,
            "results": results
        }


class TargetComparison(BaseComparison):

    def __init__(self, kpi_id,Target):
        super().__init__(kpi_id)
        self.Target=Target

    def compare(self,values):
        return {
            
            store_id: value/self.Target*100
            for store_id, value in values.items()
        }


if __name__ == "__main__":

    values = {
        "S001": 20,
        "S002": 25,
        "S003": 30
    }

    # base = BaseComparison("sales_per_sqft")
    # print("Parent class:", base.kpi_id)

    fair = FairComparison("sales_per_sqft")
    print("\nFair comparison:")
    print(fair.compare(values))
    
    target_compare=TargetComparison("sales_per_sqft",30)
    print("\nTarget comparison:")
    print(target_compare.compare(values))
