from collections import defaultdict
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional
from .models import CatalogueGovernanceError, KPIDefinition


class KPICatalogue:
    def __init__(self, initial_entries: Optional[Iterable[KPIDefinition]] = None) -> None:
        self._by_kpi: Dict[str, List[KPIDefinition]] = defaultdict(list)
        if initial_entries:
            for item in initial_entries:
                self.add_definition(item)

    def add_definition(self, item: KPIDefinition) -> None:
        chain = self._by_kpi[item.kpi_id]
        for existing in chain:
            if existing.version == item.version:
                raise CatalogueGovernanceError(
                    f"{item.kpi_id} already contains version {item.version}."
                )
            if self._windows_collide(existing, item):
                raise CatalogueGovernanceError(
                    f"Version {item.version} collides with v{existing.version} for {item.kpi_id}."
                )
        chain.append(item)
        chain.sort(key=lambda entry: entry.version)

    @staticmethod
    def _windows_collide(first: KPIDefinition, second: KPIDefinition) -> bool:
        first_end = first.effective_to or date.max
        second_end = second.effective_to or date.max
        return max(first.effective_from, second.effective_from) <= min(first_end, second_end)

    def resolve_for_date(self, kpi_id: str, business_date: date) -> Optional[KPIDefinition]:
        for entry in self._by_kpi.get(kpi_id, ()):
            if entry.covers_date(business_date):
                return entry
        return None

    def active_definitions(self, business_date: date) -> List[KPIDefinition]:
        matched = [
            entry
            for chain in self._by_kpi.values()
            for entry in chain
            if entry.covers_date(business_date)
        ]
        return sorted(matched, key=lambda entry: entry.kpi_id)

    def history(self, kpi_id: str) -> List[KPIDefinition]:
        return list(self._by_kpi.get(kpi_id, ()))

    def supersede(
        self,
        kpi_id: str,
        formula: str,
        numerator_source: str,
        denominator_source: Optional[str],
        effective_from: date,
        owner: str,
        unit: Optional[str] = None,
        higher_is_better: Optional[bool] = None,
    ) -> KPIDefinition:
        chain = self._by_kpi.get(kpi_id)
        if not chain:
            raise CatalogueGovernanceError(f"Unknown KPI '{kpi_id}'.")

        current = chain[-1]
        if effective_from <= current.effective_from:
            raise CatalogueGovernanceError(
                f"Effective date {effective_from} must succeed {current.effective_from}."
            )

        chain[-1] = current.close_on(effective_from - timedelta(days=1))
        successor = KPIDefinition(
            kpi_id=current.kpi_id,
            name=current.name,
            formula=formula,
            numerator_source=numerator_source,
            denominator_source=denominator_source,
            unit=unit or current.unit,
            owner=owner,
            version=current.version + 1,
            effective_from=effective_from,
            higher_is_better=(
                current.higher_is_better if higher_is_better is None else higher_is_better
            ),
        )
        self.add_definition(successor)
        return successor


def create_standard_catalogue(start_date: date = date(2025, 1, 1)) -> KPICatalogue:
    specs = [
        ("NET_SALES", "Net Sales", "net_sales", "net_sales", None, "INR", "Retail Finance", True),
        ("ATV", "Average Transaction Value", "net_sales / transactions", "net_sales", "transactions", "INR", "Store Operations", True),
        ("CONVERSION_RATE", "Conversion Rate", "(transactions / footfall) * 100", "transactions", "footfall", "%", "Store Operations", True),
        ("LABOUR_COST_PCT", "Labour Cost %", "(labour_cost / net_sales) * 100", "labour_cost", "net_sales", "%", "Workforce Management", False),
        ("SHRINKAGE_PCT", "Shrinkage %", "(shrink_value / net_sales) * 100", "shrink_value", "net_sales", "%", "Loss Prevention", False),
        ("AVAILABILITY_PCT", "In-Stock Availability %", "(in_stock_skus / active_skus) * 100", "in_stock_skus", "active_skus", "%", "Inventory Control", True),
        ("SALES_PER_SQFT", "Sales per Square Foot", "net_sales / selling_area_sqft", "net_sales", "selling_area_sqft", "INR/sqft", "Regional Operations", True),
    ]
    entries = [
        KPIDefinition(
            kpi_id=kid,
            name=title,
            formula=expr,
            numerator_source=num,
            denominator_source=den,
            unit=unit,
            owner=owner,
            version=1,
            effective_from=start_date,
            higher_is_better=hib,
        )
        for kid, title, expr, num, den, unit, owner, hib in specs
    ]
    return KPICatalogue(entries)