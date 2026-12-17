
import sys
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api import create_app
from database.base import Base
from database.db_models import StoreModel


@pytest.fixture
def region_ranking_client():

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    Base.metadata.create_all(engine)

    TestSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    store_id = f"TEST_{uuid4().hex[:12]}"

    session = TestSessionLocal()

    try:
        session.add(
            StoreModel(
                store_id=store_id,
                format="Express",
                selling_area_sqft=1800,
                region="Kerala",
                opened_on=date(2024, 1, 1),
            )
        )

        session.commit()

    finally:
        session.close()

    app = create_app(
        "testing",
        session_factory=TestSessionLocal
    )

    app.config["TESTING"] = True

    try:
        with app.test_client() as client:
            yield client
    finally:
        session = TestSessionLocal()

        try:
            store = session.get(StoreModel, store_id)

            if store is not None:
                session.delete(store)
                session.commit()
        finally:
            session.close()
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
