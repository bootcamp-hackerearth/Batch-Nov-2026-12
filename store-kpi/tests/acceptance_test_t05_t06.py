import sys
from datetime import date, datetime

from pathlib import Path

import pytest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app

from app.base import Base
from app.models.store import StoreModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.target import TargetModel
from app.models.kpi_value import KPIValueModel

from metrics.compute import compute_kpi

@pytest.fixture(scope="function")
def t05_client():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    connection = engine.connect()
    transaction = connection.begin()

    TestSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )

    Base.metadata.create_all(bind=connection)

    app = create_app(
        "testing",
        session_factory=TestSessionLocal,
    )

    app.config["TESTING"] = True

    try:
        with app.test_client() as client:
            yield client, TestSessionLocal

    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


# ==========================================
# T-05: MISSING DATA
# ==========================================

def test_t05_missing_data(t05_client):

    client, TestSessionLocal = t05_client

    store_id = "TEST_T05"
    business_date = date(2026, 12, 17)
    computed_at = datetime.now()

    with TestSessionLocal() as session:

        store = StoreModel(
            store_id=store_id,
            format="Express",
            selling_area_sqft=1800,
            region="Kerala",
            opened_on=date(2024, 1, 1),
        )

        session.add(store)


        daily_input = StoreDailyInputModel(
            store_id=store_id,
            business_date=business_date,

            net_sales=None,
            transactions=None,
            footfall=None,

            labour_cost=None,
            shrink_value=None,
            active_skus=None,
            in_stock_skus=None,

            completeness_flags={
                "net_sales": False,
                "transactions": False,
                "footfall": False,
                "labour": False,
                "stock": False,
            }
        )

        session.add(daily_input)
        session.flush()

        # 3. Retrieve KPI definitions

        definitions = session.execute(
            select(KPIDefinitionModel)
        ).scalars().all()

        # 4. Compute and save affected KPIs

        for definition in definitions:

            # Only test KPIs dependent on POS data
            if definition.numerator_source not in (
                "net_sales", "transactions", "footfall"
            ) and definition.denominator_source not in (
                "net_sales", "transactions", "footfall"
            ):
                continue

            result = compute_kpi(
                session=session,
                definition=definition,
                daily_input=daily_input,
                store=store,
                computed_at=computed_at,
            )

            session.add(
                KPIValueModel(
                    store_id=result["store_id"],
                    business_date=result["business_date"],
                    kpi_id=result["kpi_id"],
                    kpi_version=result["kpi_version"],
                    value=result["value"],
                    status=result["status"],
                    computed_at=result["computed_at"],
                )
            )

        session.commit()

    # 5. Call GET KPI endpoint

    response = client.get(
        f"/api/v1/stores/{store_id}/kpis?date={business_date}"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["store_id"] == store_id
    assert data["business_date"] == business_date.isoformat()

    assert len(data["kpis"]) > 0

    # 6. Verify missing data

    for kpi in data["kpis"]:

        assert kpi["value"] is None
        assert kpi["status"] == "missing"
