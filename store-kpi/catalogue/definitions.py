from dataclasses import dataclass
from datetime import date
from typing import Callable


@dataclass
class KpiDefinition:
    kpi_id: str
    version: int
    name: str
    formula_text: str
    unit: str
    higher_is_better: bool
    owner: str
    effective_from: date
    calculator: Callable[[dict], float]


class KpiCatalogue:
    def __init__(self):
        self.definitions = []

    def add_version(self, kpi_def: KpiDefinition):
        for item in self.definitions:
            if item.kpi_id == kpi_def.kpi_id and item.version == kpi_def.version:
                raise ValueError("This KPI version already exists")
            if item.kpi_id == kpi_def.kpi_id and item.effective_from == kpi_def.effective_from:
                raise ValueError("Two versions cannot start on the same date")
        self.definitions.append(kpi_def)

    def get_effective_definition(self, kpi_id: str, business_date: date) -> KpiDefinition:
        matching = [
            d for d in self.definitions
            if d.kpi_id == kpi_id and d.effective_from <= business_date
        ]
        if not matching:
            raise KeyError(f"No KPI definition found for {kpi_id} on {business_date}")
        matching.sort(key=lambda d: (d.effective_from, d.version))
        return matching[-1]

    def restate_range(
        self,
        kpi_id: str,
        target_version: int,
        rows: list[dict],
        date_from: date,
        date_to: date,
        is_admin: bool,
    ) -> list[dict]:
        if not is_admin:
            raise PermissionError("Only admin can run a restatement")

        target_def = None
        for d in self.definitions:
            if d.kpi_id == kpi_id and d.version == target_version:
                target_def = d
                break

        if target_def is None:
            raise KeyError(f"Version {target_version} not found for {kpi_id}")

        restated_rows = []
        for row in rows:
            row_date = row["business_date"]
            if row.get("kpi_id") == kpi_id and date_from <= row_date <= date_to:
                new_row = dict(row)
                new_row["kpi_version"] = target_version
                if new_row.get("inputs") and new_row.get("status") != "missing":
                    new_row["value"] = target_def.calculator(new_row["inputs"])
                restated_rows.append(new_row)
        return restated_rows