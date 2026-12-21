
import os
import sys
from datetime import date, datetime
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api import create_app
from database.base import Base
from database.db_models import (
    StoreModel,
    StoreDailyInputModel,
    KPIDefinitionModel,
    KPIValueModel,
)

load_dotenv(ROOT_DIR / ".env")


@pytest.fixture(scope="function")
def t01_t02_client():

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not set in .env")

    engine = create_engine(
        database_url,
        future=True,
        pool_pre_ping=True,
    )

    Base.metadata.create_all(engine)

    connection = engine.connect()
    transaction = connection.begin()

    TestSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
        future=True,
    )

    business_date = date(2026, 12, 1)
    store_id = "TEST_T01_T02"

    try:
        with TestSessionLocal() as session:

            # 1. Create KPI definitions if they do not exist

            definitions = [
                {
                    "kpi_id": "CONVERSION_RATE",
                    "version": 1,
                    "name": "Conversion Rate",
                    "formula": "(transactions / footfall) * 100",
                    "numerator_source": "transactions",
                    "denominator_source": "footfall",
                    "unit": "percentage",
                    "higher_is_better": True,
                    "owner": "Store Operations",
                    "effective_from": date(2025, 1, 1),
                },
                {
                    "kpi_id": "LABOUR_COST_PCT",
                    "version": 1,
                    "name": "Labour Cost Percentage",
                    "formula": "(labour_cost / net_sales) * 100",
                    "numerator_source": "labour_cost",
                    "denominator_source": "net_sales",
                    "unit": "percentage",
                    "higher_is_better": False,
                    "owner": "Store Operations",
                    "effective_from": date(2025, 1, 1),
                },
            ]

            for definition in definitions:

                existing = session.get(
                    KPIDefinitionModel,
                    (
                        definition["kpi_id"],
                        definition["version"],
                    ),
                )

                if existing is None:
                    session.add(
                        KPIDefinitionModel(**definition)
                    )

            session.flush()

            # 2. Create test store

            session.merge(
                StoreModel(
                    store_id=store_id,
                    format="Express",
                    selling_area_sqft=1800,
                    region="South",
                    opened_on=date(2024, 1, 1),
                )
            )

            session.flush()

            # 3. Create daily input

            session.merge(
                StoreDailyInputModel(
                    store_id=store_id,
                    business_date=business_date,
                    net_sales=90000,
                    transactions=180,
                    footfall=600,
                    labour_cost=14400,
                    shrink_value=900,
                    active_skus=500,
                    in_stock_skus=485,
                    completeness_flags={
                        "pos": "OK",
                        "footfall": "OK",
                        "labour": "OK",
                        "stock": "OK",
                    },
                )
            )

            session.flush()

            # 4. Create computed KPI values

            session.merge(
                KPIValueModel(
                    store_id=store_id,
                    business_date=business_date,
                    kpi_id="CONVERSION_RATE",
                    kpi_version=1,
                    value=30.0,
                    status="ON_TRACK",
                    computed_at=datetime(2026, 12, 2, 4, 0),
                )
            )

            session.merge(
                KPIValueModel(
                    store_id=store_id,
                    business_date=business_date,
                    kpi_id="LABOUR_COST_PCT",
                    kpi_version=1,
                    value=16.0,
                    status="WATCH",
                    computed_at=datetime(2026, 12, 2, 4, 0),
                )
            )

            session.flush()

            # Commit the session's savepoint.
            # The outer transaction remains available for rollback.

            session.commit()

        # 5. Create Flask application

        app = create_app(
            "testing",
            session_factory=TestSessionLocal,
        )

        app.config["TESTING"] = True

        with app.test_client() as client:
            yield client

    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


# ==========================================
# T-01 CONVERSION RATE
# ==========================================

def test_t01_conversion_rate_calculation(t01_t02_client):

    response = t01_t02_client.get(
        "/api/v1/stores/TEST_T01_T02/kpis?date=2026-12-01"
    )

    assert response.status_code == 200

    payload = response.get_json()

    assert payload["success"] is True

    data = payload["data"]

    assert data["store_id"] == "TEST_T01_T02"
    assert data["date"] == "2026-12-01"

    kpis_by_id = {
        item["kpi_id"]: item
        for item in data["kpis"]
    }

    conversion = kpis_by_id["CONVERSION_RATE"]

    assert conversion["version"] == 1
    assert conversion["value"] == pytest.approx(30.0)
    assert conversion["status"] == "ON_TRACK"


# ==========================================
# T-02 LABOUR COST PERCENTAGE
# ==========================================

def test_t02_labour_percentage_calculation(t01_t02_client):

    response = t01_t02_client.get(
        "/api/v1/stores/TEST_T01_T02/kpis?date=2026-12-01"
    )

    assert response.status_code == 200

    payload = response.get_json()

    assert payload["success"] is True

    data = payload["data"]

    kpis_by_id = {
        item["kpi_id"]: item
        for item in data["kpis"]
    }

    labour = kpis_by_id["LABOUR_COST_PCT"]

    assert labour["version"] == 1
    assert labour["value"] == pytest.approx(16.0)
    assert labour["status"] == "WATCH"
