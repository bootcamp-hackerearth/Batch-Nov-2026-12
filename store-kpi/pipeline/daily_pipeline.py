import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from database_config import SessionLocal

from app.models.store import StoreModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.kpi_value import KPIValueModel

from pipeline.load import load_daily_inputs
from metrics.compute import compute_kpi

logger = logging.getLogger(__name__)

IST = ZoneInfo("Asia/Kolkata")


def run_daily_pipeline(now=None):
    """Load previous business day's inputs and calculate KPIs."""

    if now is None:
        now = datetime.now(IST)

    business_date = (now - timedelta(days=1)).date()

    logger.info("Starting daily pipeline for %s", business_date)

    with SessionLocal() as session:
        try:
            # Get all stores
            stores = session.query(StoreModel).all()
            store_ids = [store.store_id for store in stores]

            # Load daily inputs
            daily_inputs = load_daily_inputs(business_date, store_ids)

            # Save daily inputs
            for item in daily_inputs:
                session.merge(StoreDailyInputModel(**item))

            session.commit()

            # Get KPI definitions effective on the business date
            definitions = (
                session.query(KPIDefinitionModel)
                .filter(KPIDefinitionModel.effective_from <= business_date)
                .order_by(KPIDefinitionModel.effective_from)
                .all()
            )

            # Keep the latest applicable version of each KPI
            active_definitions = {}

            for definition in definitions:
                active_definitions[definition.kpi_id] = definition

            # 5. Calculate and save KPIs
            computed_at = datetime.now(IST)

            for item in daily_inputs:
                store = next(
                    (s for s in stores if s.store_id == item["store_id"]),
                    None
                )

                if store is None:
                    continue

                daily_input = session.get(
                    StoreDailyInputModel,
                    (item["store_id"], business_date)
                )

                for definition in active_definitions.values():
                    result = compute_kpi(
                        session,
                        definition,
                        daily_input,
                        store,
                        computed_at
                    )

                    session.merge(KPIValueModel(**result))

            session.commit()

            logger.info(
                "Daily pipeline completed. Stores processed: %d",
                len(daily_inputs)
            )

            return len(daily_inputs)

        except Exception:
            session.rollback()
            logger.exception("Daily pipeline failed")
            raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    result = run_daily_pipeline(
        datetime(2026, 12, 4, 4, 0, tzinfo=IST)
    )

    print("Stores processed:", result)
