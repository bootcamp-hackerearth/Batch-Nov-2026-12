from datetime import date, timedelta
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import db.models  # noqa: F401
from api.routes.regions import router as regions_router
from api.routes.stores import get_db, router as stores_router
from db.base import Base
from db.models.kpi_definition import KpiDefinitionModel
from db.models.kpi_value import KpiValueModel
from db.models.store import StoreModel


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
    app.include_router(regions_router)

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), SessionLocal


def seed_data(session):
    today = date.today()
    session.add_all(
        [
            StoreModel(
                store_id="STR-001",
                name="Store One",
                format="express",
                region="south",
                area_sqft=Decimal("2000.00"),
                is_active=True,
            ),
            StoreModel(
                store_id="STR-002",
                name="Store Two",
                format="express",
                region="south",
                area_sqft=Decimal("2200.00"),
                is_active=True,
            ),
      KpiDefinitionModel(
                kpi_id="in_stock_rate",
                version=1,
                name="In Stock Rate",
                formula_text="in_stock_skus / total_skus",
                unit="ratio",
                higher_is_better=True,
                owner="analytics",
                effective_from=date(2025, 1, 1),
            ),
            KpiValueModel(
                store_id="STR-001",
                kpi_id="in_stock_rate",
                version=1,
                business_date=today - timedelta(days=2),
                value=Decimal("0.800000"),
                status="ON_TARGET",
            ),
            KpiValueModel(
                store_id="STR-001",
                kpi_id="in_stock_rate",
                version=1,
                business_date=today - timedelta(days=1),
                value=Decimal("0.850000"),
                status="ON_TARGET",
            ),
            KpiValueModel(
                store_id="STR-002",
                kpi_id="in_stock_rate",
                version=1,
                business_date=today - timedelta(days=1),
                value=Decimal("0.950000"),
                status="ON_TARGET",
            ),
        ]
    )
    session.commit()


def test_trend_404_unknown_kpi():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        seed_data(session)

    resp = client.get("/api/v1/stores/STR-001/trend?kpi=unknown_kpi&days=7")
    assert resp.status_code == 404


def test_trend_200_returns_ordered_points():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        seed_data(session)

    resp = client.get("/api/v1/stores/STR-001/trend?kpi=in_stock_rate&days=7")
    assert resp.status_code == 200
    body = resp.json()
    assert body["store_id"] == "STR-001"
    assert body["kpi_id"] == "in_stock_rate"
    assert len(body["points"]) == 2
    assert Decimal(body["points"][0]["value"]) == Decimal("0.800000")
    assert Decimal(body["points"][1]["value"]) == Decimal("0.850000")


def test_ranking_404_unknown_region():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        seed_data(session)

    resp = client.get("/api/v1/regions/unknown-region/ranking?kpi=in_stock_rate")
    assert resp.status_code == 404


def test_ranking_404_unknown_kpi():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        seed_data(session)

    resp = client.get("/api/v1/regions/south/ranking?kpi=nonexistent_kpi")
    assert resp.status_code == 404


def test_ranking_200_sorted_by_value():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        seed_data(session)

    resp = client.get("/api/v1/regions/south/ranking?kpi=in_stock_rate")
    assert resp.status_code == 200
    body = resp.json()
    assert body["region"] == "south"
    assert body["kpi_id"] == "in_stock_rate"
    assert len(body["rankings"]) == 2
    assert body["rankings"][0]["store_id"] == "STR-002"
    assert body["rankings"][0]["rank"] == 1
    assert body["rankings"][1]["store_id"] == "STR-001"
    assert body["rankings"][1]["rank"] == 2