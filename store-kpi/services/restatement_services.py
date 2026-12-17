
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from database.db_models import (
    StoreModel,
    StoreDailyInputModel,
    KPIDefinitionModel,
    KPIValueModel,
    TargetModel,
)

from metrics.compute import compute_kpi


def recompute_kpi_range(session, kpi_id, start_date, end_date):

    try:
        # 1. Find the latest KPI version effective
        # on the beginning of the requested range.

        definition = session.scalars(
            select(KPIDefinitionModel)
            .where(
                KPIDefinitionModel.kpi_id == kpi_id,
                KPIDefinitionModel.effective_from <= start_date
            )
            .order_by(
                KPIDefinitionModel.effective_from.desc(),
                KPIDefinitionModel.version.desc()
            )
        ).first()

        if definition is None:
            raise LookupError(
                "No applicable KPI version found"
            )

        # 2. Retrieve daily inputs in the requested range.

        daily_inputs = session.scalars(
            select(StoreDailyInputModel)
            .where(
                StoreDailyInputModel.business_date >= start_date,
                StoreDailyInputModel.business_date <= end_date
            )
            .order_by(
                StoreDailyInputModel.business_date
            )
        ).all()

        # 3. Retrieve and calculate KPI for each store/date.

        computed_count = 0

        for raw_input in daily_inputs:

            store = session.get(
                StoreModel,
                raw_input.store_id
            )

            if store is None:
                continue

            target_month = raw_input.business_date.replace(
                day=1
            )

            targets = session.scalars(
                select(TargetModel).where(
                    TargetModel.format == store.format,
                    TargetModel.month == target_month,
                    TargetModel.kpi_id == kpi_id
                )
            ).all()

            # 4. Compute using the selected new version.

            result = compute_kpi(
                raw_input=raw_input,
                store=store,
                kpi=definition,
                targets=targets
            )

            # 5. Insert a new version record.
            # Old version records remain unchanged.

            new_record = KPIValueModel(
                store_id=result.store_id,
                business_date=result.business_date,
                kpi_id=result.kpi_id,
                kpi_version=result.kpi_version,
                value=(
                    Decimal(str(result.value))
                    if result.value is not None
                    else None
                ),
                status=result.status,
                computed_at=result.computed_at
            )

            session.merge(new_record)

            computed_count += 1

        # 6. Commit all new records.

        session.commit()

        return {
            "kpi_id": kpi_id,
            "version": definition.version,
            "records_recomputed": computed_count
        }

    except Exception:
        session.rollback()
        raise
