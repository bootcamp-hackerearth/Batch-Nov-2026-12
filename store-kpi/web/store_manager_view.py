from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Optional, Sequence

from catalogue.catalogue import KPICatalogue
from metrics.models import KPIValue
from metrics.status import TargetBook, attainment_ratio
from pipeline.models import Store


SEVERITY_ORDER = {"OFF_TRACK": 0, "WATCH": 1, "ON_TRACK": 2, "NO_TARGET": 3, "INCOMPLETE": 4}


@dataclass(frozen=True)
class DailyMetricSummary:
    kpi_id: str
    name: str
    unit: str
    value: Optional[float]
    target_value: Optional[float]
    attainment_pct: Optional[float]
    status: str


@dataclass(frozen=True)
class StoreDashboardPayload:
    store_id: str
    region: str
    format: str
    business_date: date
    daily_kpis: List[DailyMetricSummary]
    seven_day_trend: Dict[str, List[Dict[str, object]]]
    bottom_three_kpis: List[DailyMetricSummary]
    incomplete_alert: bool


def render_store_manager_payload(
    store: Store,
    business_date: date,
    kpi_values: Sequence[KPIValue],
    catalogue: KPICatalogue,
    target_book: Optional[TargetBook] = None,
    decimals: int = 2,
) -> StoreDashboardPayload:
    start_day = business_date - timedelta(days=6)
    date_axis = [start_day + timedelta(days=offset) for offset in range(7)]

    lookup = {
        (kv.kpi_id, kv.business_date): kv
        for kv in kpi_values
        if kv.store_id == store.store_id and start_day <= kv.business_date <= business_date
    }

    cards: List[DailyMetricSummary] = []
    trends: Dict[str, List[Dict[str, object]]] = {}

    for defn in catalogue.active_definitions(business_date):
        latest = lookup.get((defn.kpi_id, business_date))
        val = latest.value if latest else None
        status = latest.status if latest else "INCOMPLETE"

        target_obj = target_book.lookup(store.format, business_date, defn.kpi_id) if target_book else None
        t_val = target_obj.target_value if target_obj else None
        att = (
            round(raw, decimals)
            if (val is not None and t_val is not None and (raw := attainment_ratio(val, t_val, defn.higher_is_better)) is not None)
            else None
        )

        cards.append(
            DailyMetricSummary(
                kpi_id=defn.kpi_id,
                name=defn.name,
                unit=defn.unit,
                value=val,
                target_value=t_val,
                attainment_pct=att,
                status=status,
            )
        )

        trends[defn.kpi_id] = [
            {
                "business_date": day.isoformat(),
                "value": lookup[(defn.kpi_id, day)].value if (defn.kpi_id, day) in lookup else None,
                "status": lookup[(defn.kpi_id, day)].status if (defn.kpi_id, day) in lookup else "INCOMPLETE",
            }
            for day in date_axis
        ]

    ranked_worst = sorted(
        (c for c in cards if c.value is not None and c.status in {"OFF_TRACK", "WATCH", "ON_TRACK"}),
        key=lambda c: (SEVERITY_ORDER[c.status], c.attainment_pct if c.attainment_pct is not None else float("inf"), c.kpi_id),
    )[:3]

    return StoreDashboardPayload(
        store_id=store.store_id,
        region=store.region,
        format=store.format,
        business_date=business_date,
        daily_kpis=cards,
        seven_day_trend=trends,
        bottom_three_kpis=ranked_worst,
        incomplete_alert=any(c.status == "INCOMPLETE" for c in cards),
    )