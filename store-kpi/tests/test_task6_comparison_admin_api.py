from datetime import date, timedelta
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import db.models  # noqa: F401
from api.routes.admin import router as admin_router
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
    app.include_router(admin_router)

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), SessionLocal


def seed_comparison_data(session, *, include_third_store: bool):
    kpi_date = date.today() - timedelta(days=1)
    stores = [
        StoreModel(
            store_id="STR-001",
            name="Express One",
            format="express",
            region="south",
            area_sqft=Decimal("2000.00"),
            is_active=True,
        ),
        StoreModel(
            store_id="STR-002",
            name="Express Two",
            format="express",
            region="south",
            area_sqft=Decimal("2100.00"),
            is_active=True,
        ),
    ]
    if include_third_store:
        stores.append(
            StoreModel(
                store_id="STR-003",
                name="Express Three",
                format="express",
                region="north",
                area_sqft=Decimal("2200.00"),
                is_active=True,
            )
        )

    session.add_all(stores)
    session.add(
        KpiDefinitionModel(
            kpi_id="in_stock_rate",
            version=1,
            name="In Stock Rate",
            formula_text="in_stock_skus / total_skus",
            unit="ratio",
            higher_is_better=True,
            owner="analytics",
            effective_from=date(2025, 1, 1),
        )
    )
    session.add_all(
        [
            KpiValueModel(
                store_id="STR-001",
                kpi_id="in_stock_rate",
                version=1,
                business_date=kpi_date,
                value=Decimal("0.900000"),
                status="ON_TARGET",
            ),
            KpiValueModel(
                store_id="STR-002",
                kpi_id="in_stock_rate",
                version=1,
                business_date=kpi_date,
                value=Decimal("0.600000"),
                status="BELOW_TARGET",
            ),
        ]
    )
    if include_third_store:
        session.add(
            KpiValueModel(
                store_id="STR-003",
                kpi_id="in_stock_rate",
                version=1,
                business_date=kpi_date,
                value=Decimal("0.600000"),
                status="BELOW_TARGET",
            )
        )
    session.commit()
    return kpi_date


def test_comparison_404_fewer_than_3_stores_in_format():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        kpi_date = seed_comparison_data(session, include_third_store=False)

    resp = client.get(f"/api/v1/stores/STR-001/comparison?date={kpi_date.isoformat()}")
    assert resp.status_code == 404


def test_comparison_200_format_adjusted_index():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        kpi_date = seed_comparison_data(session, include_third_store=True)

    resp = client.get(f"/api/v1/stores/STR-001/comparison?date={kpi_date.isoformat()}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["store_id"] == "STR-001"
    assert body["format"] == "express"
    assert body["format_store_count"] == 3
    assert len(body["comparisons"]) == 1
    item = body["comparisons"][0]
    assert item["kpi_id"] == "in_stock_rate"
    # Values are 0.90, 0.60, 0.60 -> average is 0.70; 0.90 / 0.70 * 100 = 128.57
    assert Decimal(item["format_avg"]) == Decimal("0.700000")
    assert Decimal(item["format_index"]) == Decimal("128.57")


def test_admin_create_kpi_definition_201_and_overlap_409():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        session.add(
            KpiDefinitionModel(
                kpi_id="conversion_rate",
                version=1,
                name="Conversion Rate",
                formula_text="orders / visits",
                unit="ratio",
                higher_is_better=True,
                owner="analytics",
                effective_from=date(2025, 1, 1),
            )
        )
        session.commit()

    # Overlapping effective_from (v1 starts 2025-01-01 with no end date) -> 409
    overlap_resp = client.post(
        "/api/v1/admin/kpi-definitions",
        json={
            "kpi_id": "conversion_rate",
            "version": 2,
            "name": "Conversion Rate v2",
            "formula_text": "completed_orders / visits",
            "unit": "ratio",
            "higher_is_better": True,
            "owner": "analytics",
            "effective_from": "2025-06-01",
        },
    )
    assert overlap_resp.status_code == 409