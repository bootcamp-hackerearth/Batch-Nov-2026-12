from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional, Tuple
from .models import KPIDefinition


class KPICatalogue:
    def __init__(self, definitions: Optional[Iterable[KPIDefinition]] = None) -> None:
        self._definitions: Dict[Tuple[str, int], KPIDefinition] = {}
        if definitions:
            for defn in definitions:
                self.register(defn)

    def register(self, definition: KPIDefinition) -> None:
        key = (definition.kpi_id, definition.version)
        if key in self._definitions:
            raise ValueError(
                f"Duplicate KPI definition: {definition.kpi_id} v{definition.version} already exists."
            )
        for existing in self.get_versions(definition.kpi_id):
            if self._dates_overlap(existing, definition):
                raise ValueError(
                    f"Effective date overlap for {definition.kpi_id} between "
                    f"v{existing.version} and v{definition.version}."
                )
        self._definitions[key] = definition

    @staticmethod
    def _dates_overlap(a: KPIDefinition, b: KPIDefinition) -> bool:
        a_end = a.effective_to or date.max
        b_end = b.effective_to or date.max
        return a.effective_from <= b_end and b.effective_from <= a_end

    def get_active(self, business_date: date) -> List[KPIDefinition]:
        active = [
            defn for defn in self._definitions.values()
            if defn.is_effective_on(business_date)
        ]
        return sorted(active, key=lambda d: d.kpi_id)

    def get_kpi(self, kpi_id: str, business_date: date) -> Optional[KPIDefinition]:
        for defn in self._definitions.values():
            if defn.kpi_id == kpi_id and defn.is_effective_on(business_date):
                return defn
        return None

    def get_versions(self, kpi_id: str) -> List[KPIDefinition]:
        versions = [d for d in self._definitions.values() if d.kpi_id == kpi_id]
        return sorted(versions, key=lambda d: d.version)

    def publish_new_version(
        self,
        kpi_id: str,
        formula: str,
        numerator_source: str,
        denominator_source: Optional[str],
        effective_from: date,
        owner: str,
        name: Optional[str] = None,
        unit: Optional[str] = None,
        higher_is_better: Optional[bool] = None,
    ) -> KPIDefinition:
        versions = self.get_versions(kpi_id)
        if not versions:
            raise KeyError(f"Cannot publish new version: '{kpi_id}' does not exist in catalogue.")

        latest = versions[-1]
        if effective_from <= latest.effective_from:
            raise ValueError(
                f"New version effective_from ({effective_from}) must be after "
                f"current version effective_from ({latest.effective_from})."
            )

        # Close prior version one day before the new version takes effect
        closed_prior = KPIDefinition(
            kpi_id=latest.kpi_id,
            name=latest.name,
            formula=latest.formula,
            numerator_source=latest.numerator_source,
            denominator_source=latest.denominator_source,
            unit=latest.unit,
            owner=latest.owner,
            version=latest.version,
            effective_from=latest.effective_from,
            higher_is_better=latest.higher_is_better,
            effective_to=effective_from - timedelta(days=1),
        )
        self._definitions[(latest.kpi_id, latest.version)] = closed_prior

        new_defn = KPIDefinition(
            kpi_id=latest.kpi_id,
            name=name or latest.name,
            formula=formula,
            numerator_source=numerator_source,
            denominator_source=denominator_source,
            unit=unit or latest.unit,
            owner=owner,
            version=latest.version + 1,
            effective_from=effective_from,
            higher_is_better=latest.higher_is_better if higher_is_better is None else higher_is_better,
        )
        self.register(new_defn)
        return new_defn


def build_default_catalogue(effective_from: date = date(2025, 1, 1)) -> KPICatalogue:
    kpis = [
        KPIDefinition(
            kpi_id="NET_SALES",
            name="Net Sales",
            formula="net_sales",
            numerator_source="net_sales",
            denominator_source=None,
            unit="INR",
            owner="Retail Finance",
            version=1,
            effective_from=effective_from,
            higher_is_better=True,
        ),
        KPIDefinition(
            kpi_id="ATV",
            name="Average Transaction Value",
            formula="net_sales / transactions",
            numerator_source="net_sales",
            denominator_source="transactions",
            unit="INR",
            owner="Store Operations",
            version=1,
            effective_from=effective_from,
            higher_is_better=True,
        ),
        KPIDefinition(
            kpi_id="CONVERSION_RATE",
            name="Conversion Rate",
            formula="(transactions / footfall) * 100",
            numerator_source="transactions",
            denominator_source="footfall",
            unit="%",
            owner="Store Operations",
            version=1,
            effective_from=effective_from,
            higher_is_better=True,
        ),
        KPIDefinition(
            kpi_id="LABOUR_COST_PCT",
            name="Labour Cost %",
            formula="(labour_cost / net_sales) * 100",
            numerator_source="labour_cost",
            denominator_source="net_sales",
            unit="%",
            owner="Workforce Management",
            version=1,
            effective_from=effective_from,
            higher_is_better=False,
        ),
        KPIDefinition(
            kpi_id="SHRINKAGE_PCT",
            name="Shrinkage %",
            formula="(shrink_value / net_sales) * 100",
            numerator_source="shrink_value",
            denominator_source="net_sales",
            unit="%",
            owner="Loss Prevention",
            version=1,
            effective_from=effective_from,
            higher_is_better=False,
        ),
        KPIDefinition(
            kpi_id="AVAILABILITY_PCT",
            name="In-Stock Availability %",
            formula="(in_stock_skus / active_skus) * 100",
            numerator_source="in_stock_skus",
            denominator_source="active_skus",
            unit="%",
            owner="Inventory Control",
            version=1,
            effective_from=effective_from,
            higher_is_better=True,
        ),
        KPIDefinition(
            kpi_id="SALES_PER_SQFT",
            name="Sales per Square Foot",
            formula="net_sales / selling_area_sqft",
            numerator_source="net_sales",
            denominator_source="selling_area_sqft",
            unit="INR/sqft",
            owner="Regional Operations",
            version=1,
            effective_from=effective_from,
            higher_is_better=True,
        ),
    ]
    return KPICatalogue(kpis)