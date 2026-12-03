from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from metrics.compute import run_kpi_computation
from metrics.models import KPIValue
from metrics.status import TargetBook, apply_targets
from pipeline.models import Store, StoreDailyInput
from .catalogue import KPICatalogue
from .models import CatalogueGovernanceError, KPIDefinition


@dataclass(frozen=True)
class RestatementAuditRecord:
    store_id: str
    business_date: date
    kpi_id: str
    previous_version: int
    restated_version: int
    previous_value: Optional[float]
    restated_value: Optional[float]
    previous_status: str
    restated_status: str
    reason: str
    recorded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class FormulaChangeOutcome:
    prior_definition: KPIDefinition
    new_definition: KPIDefinition
    all_version_rows: List[KPIValue]
    new_version_rows: List[KPIValue]
    audit_trail: List[RestatementAuditRecord]


def publish_formula_version(
    catalogue: KPICatalogue,
    kpi_id: str,
    new_formula: str,
    numerator_source: str,
    denominator_source: Optional[str],
    effective_from: date,
    owner: str,
    unit: Optional[str] = None,
    higher_is_better: Optional[bool] = None,
) -> Tuple[KPIDefinition, KPIDefinition]:
    existing_versions = catalogue.history(kpi_id)
    if not existing_versions:
        raise CatalogueGovernanceError(f"Cannot version unknown KPI '{kpi_id}'.")

    new_definition = catalogue.supersede(
        kpi_id=kpi_id,
        formula=new_formula,
        numerator_source=numerator_source,
        denominator_source=denominator_source,
        effective_from=effective_from,
        owner=owner,
        unit=unit,
        higher_is_better=higher_is_better,
    )
    updated_prior = catalogue.history(kpi_id)[-2]
    return updated_prior, new_definition


def apply_formula_change_and_restate(
    catalogue: KPICatalogue,
    kpi_id: str,
    new_formula: str,
    numerator_source: str,
    denominator_source: Optional[str],
    effective_from: date,
    owner: str,
    stores: Sequence[Store],
    daily_inputs: Iterable[StoreDailyInput],
    prior_values: Sequence[KPIValue],
    target_book: Optional[TargetBook] = None,
    unit: Optional[str] = None,
    higher_is_better: Optional[bool] = None,
    reason: Optional[str] = None,
    recorded_at: Optional[datetime] = None,
    reference_clock: Optional[datetime] = None,
) -> FormulaChangeOutcome:
    ts = recorded_at or datetime.now(timezone.utc)
    prior_def, new_def = publish_formula_version(
        catalogue=catalogue,
        kpi_id=kpi_id,
        new_formula=new_formula,
        numerator_source=numerator_source,
        denominator_source=denominator_source,
        effective_from=effective_from,
        owner=owner,
        unit=unit,
        higher_is_better=higher_is_better,
    )

    all_inputs = list(daily_inputs)
    audit_reason = reason or f"Formula updated to v{new_def.version} effective {effective_from.isoformat()}"

    affected_dates = sorted(
        {
            kv.business_date
            for kv in prior_values
            if kv.kpi_id == kpi_id and kv.business_date >= effective_from
        }
    )

    latest_prior_by_key: Dict[Tuple[str, date], KPIValue] = {}
    for kv in prior_values:
        if kv.kpi_id == kpi_id and kv.business_date >= effective_from:
            key = (kv.store_id, kv.business_date)
            if key not in latest_prior_by_key or kv.kpi_version > latest_prior_by_key[key].kpi_version:
                latest_prior_by_key[key] = kv

    new_version_rows: List[KPIValue] = []
    audit_trail: List[RestatementAuditRecord] = []

    for day in affected_dates:
        recomputed = [
            kv
            for kv in run_kpi_computation(
                day, stores, all_inputs, catalogue, timestamp=ts, reference_clock=reference_clock
            )
            if kv.kpi_id == kpi_id
        ]
        if target_book is not None:
            recomputed = apply_targets(recomputed, stores, target_book, catalogue)

        for fresh in recomputed:
            new_version_rows.append(fresh)
            old = latest_prior_by_key.get((fresh.store_id, day))
            if old is not None and (
                old.value != fresh.value
                or old.status != fresh.status
                or old.kpi_version != fresh.kpi_version
            ):
                audit_trail.append(
                    RestatementAuditRecord(
                        store_id=fresh.store_id,
                        business_date=day,
                        kpi_id=kpi_id,
                        previous_version=old.kpi_version,
                        restated_version=fresh.kpi_version,
                        previous_value=old.value,
                        restated_value=fresh.value,
                        previous_status=old.status,
                        restated_status=fresh.status,
                        reason=audit_reason,
                        recorded_at=ts,
                    )
                )

    # R-05: Keep all existing rows untouched and append new version rows
    combined_rows = sorted(
        list(prior_values) + new_version_rows,
        key=lambda kv: (kv.business_date, kv.store_id, kv.kpi_id, kv.kpi_version),
    )

    return FormulaChangeOutcome(
        prior_definition=prior_def,
        new_definition=new_def,
        all_version_rows=combined_rows,
        new_version_rows=new_version_rows,
        audit_trail=audit_trail,
    )