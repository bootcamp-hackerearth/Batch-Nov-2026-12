from datetime import date, datetime

from app.models.store import StoreModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.target import TargetModel

from metrics.compute import compute_kpi

from tests.conftest import test_db, test_client


def test_t01_conversion_rate(test_db):

    business_date = date(2026, 12, 17)

    with test_db() as session:

        store = StoreModel(
            store_id="TEST_T01",
            format="Express",
            selling_area_sqft=1800,
            region="Kerala",
            opened_on=date(2024, 1, 1)
        )

        definition = KPIDefinitionModel(
            kpi_id="KPI001",
            version=1,
            name="conversion_rate",
            formula="transactions / footfall",
            numerator_source="transactions",
            denominator_source="footfall",
            unit="ratio",
            higher_is_better=True,
            owner="Store Operations",
            effective_from=date(2026, 1, 1)
        )

        daily_input = StoreDailyInputModel(
            store_id="TEST_T01",
            business_date=business_date,
            transactions=400,
            footfall=1000,
            completeness_flags={
                "transactions": True,
                "footfall": True
            }
        )

        target = TargetModel(
            format="Express",
            month=date(2026, 12, 1),
            kpi_id="KPI001",
            target_value=0.5
        )

        session.add_all([store, definition, daily_input, target])
        session.commit()

        result = compute_kpi(
            session,
            definition,
            daily_input,
            store,
            datetime.now()
        )

        assert result["value"] == 0.40


def test_t02_labour_percentage(test_db):

    business_date = date(2026, 12, 17)

    with test_db() as session:

        store = StoreModel(
            store_id="TEST_T02",
            format="Express",
            selling_area_sqft=1800,
            region="Kerala",
            opened_on=date(2024, 1, 1)
        )

        definition = KPIDefinitionModel(
            kpi_id="KPI003",
            version=1,
            name="labour_pct",
            formula="100 * labour_cost / net_sales",
            numerator_source="labour_cost",
            denominator_source="net_sales",
            unit="percent",
            higher_is_better=False,
            owner="Store Operations",
            effective_from=date(2026, 1, 1)
        )

        daily_input = StoreDailyInputModel(
            store_id="TEST_T02",
            business_date=business_date,
            net_sales=400000,
            labour_cost=50000,
            completeness_flags={
                "net_sales": True,
                "labour": True
            }
        )

        target = TargetModel(
            format="Express",
            month=date(2026, 12, 1),
            kpi_id="KPI003",
            target_value=15
        )

        session.add_all([store, definition, daily_input, target])
        session.commit()

        result = compute_kpi(
            session,
            definition,
            daily_input,
            store,
            datetime.now()
        )

        assert result["value"] == 12.5
