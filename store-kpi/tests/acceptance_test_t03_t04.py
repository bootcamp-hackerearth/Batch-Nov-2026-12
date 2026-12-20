from datetime import date, datetime

from app.models.store import StoreModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.target import TargetModel

from metrics.compute import compute_kpi

import pytest


def test_t03_status_higher_is_better(test_db):

    business_date = date(2026, 12, 17)

    with test_db() as session:

        store = StoreModel(
            store_id="TEST_T03",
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
            store_id="TEST_T03",
            business_date=business_date,
            transactions=97,     # gives acceptance as 97 % -> status = watch
            footfall=100,
            completeness_flags={
                "transactions": True,
                "footfall": True
            }
        )

        target = TargetModel(
            format="Express",
            month=date(2026, 12, 1),
            kpi_id="KPI001",
            target_value=1.0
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

        assert result["value"] == 0.97
        assert result["status"] == "watch"


def test_t04_status_lower_is_better(test_db):

    business_date = date(2026, 12, 17)

    with test_db() as session:

        store = StoreModel(
            store_id="TEST_T04",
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
            store_id="TEST_T04",
            business_date=business_date,
            net_sales=1000,
            labour_cost=132,
            completeness_flags={
                "net_sales": True,
                "labour": True
            }
        )

        target = TargetModel(
            format="Express",
            month=date(2026, 12, 1),
            kpi_id="KPI003",
            target_value=12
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

        assert result["value"] == pytest.approx(13.2)
        assert result["status"] == "watch"
