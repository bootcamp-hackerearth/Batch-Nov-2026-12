
import os
import sys
from datetime import date
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api import create_app
from database.db_models import StoreModel

load_dotenv(ROOT_DIR / ".env")


@pytest.fixture(scope="function")
def region_ranking_client():
    """Flask test client backed by MySQL with transaction rollback."""

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not set in .env")

    engine = create_engine(
        database_url,
        future=True,
        pool_pre_ping=True,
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

    session = TestSessionLocal()

    try:
        store_id = "TEST_REGION_09_10"

        session.add(
            StoreModel(
                store_id=store_id,
                format="Express",
                selling_area_sqft=1800,
                region="Kerala",
                opened_on=date(2024, 1, 1),
            )
        )

        session.flush()

    except Exception:
        transaction.rollback()
        raise

    finally:
        session.close()

    app = create_app(
        "testing",
        session_factory=TestSessionLocal,
    )

    app.config["TESTING"] = True

    try:
        with app.test_client() as client:
            yield client

    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


# ==========================================
# T-09: UNKNOWN REGION
# ==========================================

def test_t09_unknown_region(region_ranking_client):

    response = region_ranking_client.get(
        "/api/v1/regions/Unknown/ranking?kpi=sales_per_sqft"
    )

    assert response.status_code == 404

    data = response.get_json()

    assert data["success"] is False
    assert data["message"] == "Unknown region"


# ==========================================
# T-10: UNKNOWN KPI
# ==========================================

def test_t10_unknown_kpi(region_ranking_client):

    response = region_ranking_client.get(
        "/api/v1/regions/Kerala/ranking?kpi=unknown_kpi"
    )

    assert response.status_code == 404

    data = response.get_json()

    assert data["success"] is False
    assert data["message"] == "Unknown KPI"
