from datetime import date, datetime

from app.models.store import StoreModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.kpi_value import KPIValueModel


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