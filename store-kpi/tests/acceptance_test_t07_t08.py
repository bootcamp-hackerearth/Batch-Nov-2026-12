from datetime import date, datetime

from app.models.store import StoreModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.kpi_value import KPIValueModel
from pipeline import daily_pipeline
from app.models.store_daily_input import StoreDailyInputModel
from app.models.kpi_value import KPIValueModel

from zoneinfo import ZoneInfo

from config import TIMEZONE


def test_t07_fair_comparison(test_client, test_db):

    business_date = date(2026, 12, 15)
    computed_at = datetime.now()

    stores = [
        StoreModel(
            store_id="TEST_T07_1",
            format="Supermarket",
            selling_area_sqft=5000,
            region="North",
            opened_on=date(2025, 12, 2)
        ),
        StoreModel(
            store_id="TEST_T07_2",
            format="Supermarket",
            selling_area_sqft=4500,
            region="North",
            opened_on=date(2025, 12, 2)
        ),
        StoreModel(
            store_id="TEST_T07_3",
            format="Supermarket",
            selling_area_sqft=4000,
            region="West",
            opened_on=date(2025, 12, 2)
        )
    ]

    with test_db() as session:

        session.add_all(stores)

        definition = KPIDefinitionModel(
            kpi_id="KPI006",
            version=1,
            name="sales_per_sqft",
            formula="net_sales / selling_area_sqft",
            numerator_source="net_sales",
            denominator_source="selling_area_sqft",
            unit="currency_per_sqft",
            higher_is_better=True,
            effective_from=date(2026, 1, 1)
        )

        session.add(definition)

        values = [
            KPIValueModel(
                store_id="TEST_T07_1",
                business_date=business_date,
                kpi_id="KPI006",
                kpi_version=1,
                value=500,
                status="on_track",
                computed_at=computed_at
            ),
            KPIValueModel(
                store_id="TEST_T07_2",
                business_date=business_date,
                kpi_id="KPI006",
                kpi_version=1,
                value=400,
                status="on_track",
                computed_at=computed_at
            ),
            KPIValueModel(
                store_id="TEST_T07_3",
                business_date=business_date,
                kpi_id="KPI006",
                kpi_version=1,
                value=400,
                status="on_track",
                computed_at=computed_at
            )
        ]

        session.add_all(values)
        session.commit()

    response = test_client.get(
        f"/api/v1/stores/TEST_T07_1/comparison?date={business_date}"
    )

    assert response.status_code == 200

    results = response.get_json()

    result = next(
        item for item in results
        if item["kpi_id"] == "KPI006"
    )

    assert result["index"] == 125.0

def test_t08_daily_pipeline_timing(test_db, monkeypatch):

    # Use the in-memory test database
    monkeypatch.setattr(daily_pipeline, "SessionLocal", test_db)

    # Insert one test store
    with test_db() as session:
        store = StoreModel(
            store_id="S001",
            format="Supermarket",
            selling_area_sqft=5000,
            region="North",
            opened_on=date(2025, 12, 2)
        )
        session.add(store)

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
        session.add(definition)
        session.commit()

    # Mock the daily input feed
    monkeypatch.setattr(
        daily_pipeline,
        "load_daily_inputs",
        lambda business_date, store_ids: [{
            "store_id": "S001",
            "business_date": business_date,
            "net_sales": 50000,
            "transactions": 400,
            "footfall": 1000,
            "labour_cost": 5000,
            "shrink_value": 500,
            "active_skus": 1000,
            "in_stock_skus": 950,
            "completeness_flags": {
                "net_sales": True,
                "transactions": True,
                "footfall": True,
                "labour": True,
                "stock": True
            }
        }]
    )

    # Mock KPI calculation
    monkeypatch.setattr(
        daily_pipeline,
        "compute_kpi",
        lambda session, definition, daily_input, store, computed_at: {
            "store_id": "S001",
            "business_date": daily_input.business_date,
            "kpi_id": "KPI001",
            "kpi_version": 1,
            "value": 0.4,
            "status": "on_track",
            "computed_at": computed_at
        }
    )

    # Simulate pipeline running at 04:00 IST
    run_time = datetime(2026, 12, 4, 4, 0, tzinfo=ZoneInfo(TIMEZONE))

    result = daily_pipeline.run_daily_pipeline(run_time)

    assert result == 1

    # Verify previous day's data was saved
    with test_db() as session:
        daily_input = session.get(
            StoreDailyInputModel,
            ("S001", date(2026, 12, 3))
        )

        kpi = session.get(
            KPIValueModel,
            ("S001", date(2026, 12, 3), "KPI001", 1)
        )

        assert daily_input is not None
        assert kpi is not None
        assert float(kpi.value) == 0.4 