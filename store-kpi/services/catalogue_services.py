
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database.db_models import KPIDefinitionModel


class KPINotFoundError(Exception):
    pass


class KPIOverlapError(Exception):
    pass


def create_new_kpi_version(
    session,
    kpi_id,
    formula,
    numerator_source,
    denominator_source,
    effective_from,
    owner
):
    try:
        # 1. Find latest KPI version
        statement = (
            select(KPIDefinitionModel)
            .where(KPIDefinitionModel.kpi_id == kpi_id)
            .order_by(KPIDefinitionModel.version.desc())
        )

        latest_kpi = session.scalars(statement).first()

        if latest_kpi is None:
            raise KPINotFoundError(
                f"KPI '{kpi_id}' does not exist"
            )

        # 2. Check effective date
        if effective_from <= latest_kpi.effective_from:
            raise KPIOverlapError(
                "Effective date overlaps an existing version"
            )

        # 3. Generate next version
        next_version = latest_kpi.version + 1

        # 4. Create new KPI version
        new_kpi = KPIDefinitionModel(
            kpi_id=latest_kpi.kpi_id,
            version=next_version,
            name=latest_kpi.name,
            formula=formula,

            # Updated sources
            numerator_source=numerator_source,
            denominator_source=denominator_source,

            # Preserve other properties
            unit=latest_kpi.unit,
            higher_is_better=latest_kpi.higher_is_better,
            owner=owner,
            effective_from=effective_from
        )

        # 5. Save
        session.add(new_kpi)
        session.commit()

        return new_kpi

    except IntegrityError:
        session.rollback()
        raise KPIOverlapError(
            "KPI version already exists"
        )

    except Exception:
        session.rollback()
        raise
