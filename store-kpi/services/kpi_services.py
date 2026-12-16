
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


def compute_and_store_kpis(session, store_id, business_date):
    """
    Compute and store KPIs for a particular store and business date.

    Steps:
    1. Fetch store details.
    2. Fetch daily input.
    3. Fetch applicable KPI definitions.
    4. Fetch applicable targets.
    5. Compute KPI values.
    6. Store computed values.
    7. Commit transaction.
    """

    try:
        # ---------------------------------
        # 1. Fetch store details
        # ---------------------------------

        store = session.get(StoreModel, store_id)

        if store is None:
            raise LookupError("Unknown store")

        # ---------------------------------
        # 2. Fetch daily raw input
        # ---------------------------------

        raw_input = session.get(
            StoreDailyInputModel,
            (store_id, business_date)
        )

        if raw_input is None:
            raise LookupError(
                "Daily input not found for this store and date"
            )

        # ---------------------------------
        # 3. Fetch applicable KPI definitions
        # ---------------------------------

        definitions = session.scalars(
            select(KPIDefinitionModel)
            .where(
                KPIDefinitionModel.effective_from <= business_date
            )
            .order_by(
                KPIDefinitionModel.kpi_id,
                KPIDefinitionModel.effective_from.desc(),
                KPIDefinitionModel.version.desc()
            )
        ).all()

        # Select the latest applicable version
        # of each KPI

        latest_definitions = {}

        for definition in definitions:

            if definition.kpi_id not in latest_definitions:
                latest_definitions[definition.kpi_id] = definition

        # ---------------------------------
        # 4. Fetch applicable targets
        # ---------------------------------

        target_month = business_date.replace(day=1)

        targets = session.scalars(
            select(TargetModel).where(
                TargetModel.format == store.format,
                TargetModel.month == target_month
            )
        ).all()

        # ---------------------------------
        # 5. Compute KPI values
        # ---------------------------------

        computed_values = []

        for kpi in latest_definitions.values():

            result = compute_kpi(
                raw_input=raw_input,
                store=store,
                kpi=kpi,
                targets=targets
            )

            computed_values.append(result)

        # ---------------------------------
        # 6. Store computed KPI values
        # ---------------------------------

        for result in computed_values:

            kpi_value = KPIValueModel(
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

            # Insert new record or update
            # an existing record with the same primary key

            session.merge(kpi_value)

        # ---------------------------------
        # 7. Commit transaction
        # ---------------------------------

        session.commit()

        return computed_values

    except Exception:
        session.rollback()
        raise


# ==========================================
# RETRIEVE COMPUTED KPI VALUES
# ==========================================

def get_kpi_values(session, store_id, business_date):
    """
    Retrieve already-computed KPI values.

    This function does not calculate KPIs.
    It only retrieves records from the database.
    """

    statement = (
        select(
            KPIValueModel.kpi_id,
            KPIValueModel.kpi_version,
            KPIDefinitionModel.name,
            KPIValueModel.value,
            KPIDefinitionModel.unit,
            KPIValueModel.status,
            KPIValueModel.computed_at
        )
        .join(
            KPIDefinitionModel,
            (
                KPIValueModel.kpi_id
                == KPIDefinitionModel.kpi_id
            )
            &
            (
                KPIValueModel.kpi_version
                == KPIDefinitionModel.version
            )
        )
        .where(
            KPIValueModel.store_id == store_id,
            KPIValueModel.business_date == business_date
        )
        .order_by(
            KPIValueModel.kpi_id
        )
    )

    results = session.execute(statement).all()

    kpis = []

    for row in results:

        kpis.append({
            "kpi_id": row.kpi_id,
            "version": row.kpi_version,
            "name": row.name,

            "value": (
                float(row.value)
                if row.value is not None
                else None
            ),

            "unit": row.unit,
            "status": row.status,

            "computed_at": (
                row.computed_at.isoformat()
                if row.computed_at is not None
                else None
            )
        })

    return kpis
