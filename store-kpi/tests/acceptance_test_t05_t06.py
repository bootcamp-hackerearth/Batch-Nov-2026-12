from datetime import date, datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import create_app
from app.base import Base

from app.models.store import StoreModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.kpi_value import KPIValueModel
from app.models.target import TargetModel

from app.api.routes import stores as stores_routes
from app.api.routes import admin as admin_routes

from metrics.compute import compute_kpi


@pytest.fixture
def t05_t06_client(monkeypatch):

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True
    )

    connection = engine.connect()
    transaction = connection.begin()

    TestSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True
    )

    Base.metadata.create_all(bind=connection)

    monkeypatch.setattr(stores_routes, "SessionLocal", TestSessionLocal)
    monkeypatch.setattr(admin_routes, "SessionLocal", TestSessionLocal)

    # Common test data: Store and KPI definition
    with TestSessionLocal() as session:

        session.add(StoreModel(
            store_id="TEST_T05",
            format="Express",
            selling_area_sqft=1800,
            region="Kerala",
            opened_on=date(2024, 1, 1)
        ))

        session.add(KPIDefinitionModel(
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
        ))

        session.commit()

    app = create_app()

    try:
        with app.test_client() as client:
            yield client, TestSessionLocal

    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


def test_t05_missing_data(t05_t06_client):

    client, TestSessionLocal = t05_t06_client

    with TestSessionLocal() as session:

        daily_input = StoreDailyInputModel(
            store_id="TEST_T05",
            business_date=date(2026, 12, 17),
            net_sales=100000,
            transactions=100,
            footfall=None,
            labour_cost=25000,
            shrink_value=500,
            active_skus=1000,
            in_stock_skus=950,
            completeness_flags={
                "net_sales": True,
                "transactions": True,
                "footfall": False,
                "labour": True,
                "stock": True
            }
        )
        session.add(daily_input)

        session.commit()

        definition = session.get(KPIDefinitionModel, ("KPI001", 1))
        store = session.get(StoreModel, "TEST_T05")
        result = compute_kpi(
            session,
            definition,
            daily_input,
            store,
            datetime.now()
        )

        assert result["value"] is None
        assert result["status"] == "missing"


def test_t06_restatement_keeps_history(t05_t06_client):

    client, TestSessionLocal = t05_t06_client

    business_date = date(2026, 3, 15)

    with TestSessionLocal() as session:

        # Complete daily input
        session.add(StoreDailyInputModel(
            store_id="TEST_T05",
            business_date=business_date,
            transactions=40,
            footfall=100,
            active_skus=80,
            completeness_flags={
                "transactions": True,
                "footfall": True,
                "stock": True
            }
        ))

        # Target for the store format and business month
        session.add(TargetModel(
            format="Express",
            month=date(2026, 3, 1),
            kpi_id="KPI001",
            target_value=0.5
        ))

        # Existing KPI version 1 value
        session.add(KPIValueModel(
            store_id="TEST_T05",
            business_date=business_date,
            kpi_id="KPI001",
            kpi_version=1,
            value=0.4,
            status="off_track",
            computed_at=datetime.now()
        ))

        session.commit()

    # Create KPI definition version 2
    response = client.post(
        "/api/v1/admin/kpi-definitions",
        json={
            "kpi_id": "KPI001",
            "name": "Conversion Rate",
            "formula": "transactions / active_skus",
            "numerator_source": "transactions",
            "denominator_source": "active_skus",
            "unit": "ratio",
            "higher_is_better": True,
            "owner": "Operations",
            "effective_from": "2026-04-01"
        }
    )

    assert response.status_code == 201

    # Restate using version 2
    response = client.post(
        "/api/v1/admin/restatements",
        headers={"User-Role": "admin"},
        json={
            "kpi_id": "KPI001",
            "version": 2,
            "from": "2026-03-15",
            "to": "2026-03-15"
        }
    )

    assert response.status_code == 200

    # Verify that both versions exist
    with TestSessionLocal() as session:

        v1 = session.get(
            KPIValueModel,
            ("TEST_T05", business_date, "KPI001", 1)
        )

        v2 = session.get(
            KPIValueModel,
            ("TEST_T05", business_date, "KPI001", 2)
        )

        assert float(v1.value) == 0.4
        assert float(v2.value) == 0.5