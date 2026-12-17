from datetime import date, timedelta
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import db.models  # noqa: F401
from api.routes.stores import get_db, router as stores_router
from db.base import Base
from db.models.kpi_value import KpiValueModel
from db.models.store import StoreModel
from db.models.target import TargetModel


def make_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    app = FastAPI()
    app.include_router(stores_router)

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), SessionLocal


def test_store_kpis_404_unknown_store():
    client, _ = make_client()
    past_date = (date.today() - timedelta(days=1)).isoformat()
    resp = client.get(f"/api/v1/stores/UNKNOWN-999/kpis?date={past_date}")
    assert resp.status_code == 404


def test_store_kpis_422_future_date():
    client, _ = make_client()
    future_date = (date.today() + timedelta(days=2)).isoformat()
    resp = client.get(f"/api/v1/stores/STR-001/kpis?date={future_date}")
    assert resp.status_code == 422


def test_store_kpis_200_with_target():
    client, SessionLocal = make_client()
    biz_date = date.today() - timedelta(days=1)

    with SessionLocal() as session:
        session.add(
            StoreModel(
                store_id="STR-001",
                name="Central Store",
                format="express",
                region="south",
                area_sqft=Decimal("2500.00"),
                is_active=True,
            )
        )
        session.add(
            TargetModel(
                store_id="STR-001",
                kpi_id="conversion_rate",
                period_start=biz_date.replace(day=1),
                period_end=biz_date + timedelta(days=5),
                target_value=Decimal("0.350000"),
            )
        )
        session.add(
            KpiValueModel(
                store_id="STR-001",
                kpi_id="conversion_rate",
                version=1,
                business_date=biz_date,
                value=Decimal("0.400000"),
                status="ON_TARGET",
            )
        )
        session.commit()

    resp = client.get(f"/api/v1/stores/STR-001/kpis?date={biz_date.isoformat()}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["store_id"] == "STR-001"
    assert len(body["kpis"]) == 1
    assert Decimal(body["kpis"][0]["target_value"]) == Decimal("0.350000")