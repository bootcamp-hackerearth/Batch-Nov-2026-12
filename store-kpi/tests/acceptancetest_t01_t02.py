import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api import create_app
from catalogue import create_standard_catalogue
from db.models import (
    Base,
    KPIDefinitionORM,
    StoreDailyInputORM,
    StoreORM,
    TargetORM,
)

load_dotenv(ROOT_DIR / ".env")


@pytest.fixture(scope="function")
def t01_t02_client():
    """Flask test client backed by MySQL (DATABASE_URL from .env)."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set in .env")

    engine = create_engine(database_url, future=True)
    Base.metadata.create_all(engine)  # ensures the 5 tables exist (safe if already created)

    connection = engine.connect()
    transaction = connection.begin()  # outer transaction rolled back after each test
    SessionLocal = sessionmaker(bind=connection, future=True)

    session = SessionLocal()
    try:
        catalogue = create_standard_catalogue(start_date=date(2025, 1, 1))
        for d in catalogue.active_definitions(date(2026, 12, 1)):
            session.merge(
                KPIDefinitionORM(
                    kpi_id=d.kpi_id,
                    version=d.version,
                    name=d.name,
                    formula=d.formula,
                    numerator_source=d.numerator_source,
                    denominator_source=d.denominator_source,
                    unit=d.unit,
                    higher_is_better=d.higher_is_better,
                    owner=d.owner,
                    effective_from=d.effective_from,
                    effective_to=d.effective_to,
                )
            )

        session.merge(
            StoreORM(
                store_id="S01",
                format="Express",
                selling_area_sqft=1800.0,
                region="South",
                opened_on=date(2024, 1, 1),
            )
        )

        session.merge(
            TargetORM(
                format="Express",
                month="2026-12",
                kpi_id="CONVERSION_RATE",
                target_value=30.0,
            )
        )
        session.merge(
            TargetORM(
                format="Express",
                month="2026-12",
                kpi_id="LABOUR_COST_PCT",
                target_value=15.0,
            )
        )

        session.merge(
            StoreDailyInputORM(
                store_id="S01",
                business_date=date(2026, 12, 1),
                net_sales=90000.0,
                transactions=180,
                footfall=600,
                labour_cost=14400.0,
                shrink_value=900.0,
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
    finally:
        session.close()

    fixed_clock = datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)
    app = create_app(session_factory=SessionLocal, reference_clock=fixed_clock)
    app.config["TESTING"] = True

    try:
        with app.test_client() as client:
            yield client
    finally:
        transaction.rollback()  # undo test inserts so your seeded MySQL data stays clean
        connection.close()
        engine.dispose()


def test_t01_conversion_rate_calculation(t01_t02_client):
    """T-01: Verify CONVERSION_RATE = (transactions / footfall) * 100 = (180 / 600) * 100 = 30.0%."""
    response = t01_t02_client.get("/api/v1/stores/S01/kpis?date=2026-12-01")
    assert response.status_code == 200

    payload = response.get_json()
    assert payload["store"]["store_id"] == "S01"
    assert payload["business_date"] == "2026-12-01"

    kpis_by_id = {item["kpi_id"]: item for item in payload["kpis"]}
    conversion = kpis_by_id["CONVERSION_RATE"]

    assert conversion["kpi_version"] == 1
    assert conversion["value"] == pytest.approx(30.0)
    assert conversion["target_value"] == pytest.approx(30.0)
    assert conversion["status"] == "ON_TRACK"


def test_t02_labour_percentage_calculation(t01_t02_client):
    """T-02: Verify LABOUR_COST_PCT = (labour_cost / net_sales) * 100 = (14400 / 90000) * 100 = 16.0%."""
    response = t01_t02_client.get("/api/v1/stores/S01/kpis?date=2026-12-01")
    assert response.status_code == 200

    payload = response.get_json()
    kpis_by_id = {item["kpi_id"]: item for item in payload["kpis"]}
    labour = kpis_by_id["LABOUR_COST_PCT"]

    assert labour["kpi_version"] == 1
    assert labour["value"] == pytest.approx(16.0)
    assert labour["target_value"] == pytest.approx(15.0)
    assert labour["status"] == "WATCH"